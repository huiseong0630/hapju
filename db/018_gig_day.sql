-- 답 없는 사람만 다시 부르기, 내 글 댓글 알림, 공연 날짜 바뀜 알림, 팀 확인, 순서 알리기, 당일 진행
alter table public.push_out drop constraint push_out_kind_check;
alter table public.push_out add constraint push_out_kind_check check (kind in ('new','change','cancel','notice','eve','mention','ask','gig','comment','turn'));

-- ask, gig, comment, turn은 제목(title)과 내용(text)을 미리 적어 둔다
create or replace function public.hj_push_claim() returns jsonb language plpgsql security definer set search_path = '' as $$
declare r jsonb;
begin
  delete from public.push_out where sent_at < now() - interval '3 days';
  with c as (
    update public.push_out set sent_at = now() where id in (select id from public.push_out where sent_at is null and due <= now() order by due limit 40 for update skip locked)
    returning *),
  t as (
    select c.*, s.name as team, coalesce(nullif(c.data->>'title', ''), '합주') as what,
      case when c.kind in ('new','change','cancel','eve') then hj.when_ko(c.data) || coalesce(', ' || nullif(c.data->>'place', ''), '') || case when cardinality(c.docs) > 1 then ' 외 ' || cardinality(c.docs) - 1 || '번' else '' end end as line
    from c join public.spaces s on s.id = c.space_id
    where case when c.kind in ('new','change','cancel','eve') then hj.at_ko(c.data) > now() else true end)
  select jsonb_agg(jsonb_build_object('id', p.id, 'endpoint', p.endpoint, 'p256dh', p.p256dh, 'auth', p.auth, 'msg', jsonb_build_object(
    't', left(case t.kind when 'new' then t.team || ', ' || t.what || ' 잡혔어요' when 'change' then t.team || ', ' || t.what || ' 일정이 바뀌었어요' when 'cancel' then t.team || ', ' || t.what || ' 취소됐어요'
      when 'mention' then coalesce(t.data->>'by', '누가') || '님이 나를 불렀어요 (' || t.team || ')' when 'eve' then '내일 ' || t.team || ' ' || t.what || ' 있어요' when 'notice' then t.team || ' 공지' else t.what end, 80),
    'b', left(coalesce(t.line, t.data->>'text'), 200), 's', t.space_id, 'g', t.space_id || '/' || t.key))) into r
  from t cross join lateral (select w.u from hj.push_to(t.space_id, t.data, t.kind = 'eve') w where t.to_users is null or w.u = any (t.to_users)) x join public.pushes p on p.user_id = x.u
  where x.u is distinct from t.actor;
  return coalesce(r, '[]'::jsonb);
end $$;

create function hj.push_put(sp uuid, k text, ky text, who uuid[], ttl text, txt text, at timestamptz) returns void language sql set search_path = '' as $$
  insert into public.push_out(space_id, kind, key, docs, data, actor, to_users, due) values (sp, k, ky, array[ky], jsonb_build_object('title', left(ttl, 80), 'text', left(txt, 200)), auth.uid(), who, at)
  on conflict (space_id, kind, key) where sent_at is null do update set data = excluded.data, to_users = excluded.to_users, due = excluded.due, actor = excluded.actor $$;
revoke all on function hj.push_put(uuid,text,text,uuid[],text,text,timestamptz) from public;

-- 아직 답 없는 사람한테만. 일정마다 하루 한 번. off는 알림을 안 켜서 못 보낸 사람 수
create function public.hj_ask(p_token text, p_id text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); d jsonb; l uuid[]; n int;
begin
  if p.role = 'member' then raise exception 'admin_only'; end if;
  select data into d from public.docs where space_id = p.space_id and col = 'events' and id = p_id;
  if d is null then raise exception 'gone'; end if;
  if hj.at_ko(d) < now() then raise exception 'past'; end if;
  if exists (select 1 from public.push_out where space_id = p.space_id and kind = 'ask' and key = p_id and due > now() - interval '20 hours') then raise exception 'asked'; end if;
  select coalesce(array_agg(q.user_id), '{}') into l from hj.push_to(p.space_id, d, false) w join public.people q on q.user_id = w.u and q.space_id = p.space_id and not q.kicked
    where q.id <> p.id and not exists (select 1 from unnest(hj.mine(q)) k where nullif(d->'att'->>k, '') is not null);
  select count(distinct user_id) into n from public.pushes where user_id = any (l);
  if n > 0 then perform hj.push_put(p.space_id, 'ask', p_id, l, (select name from public.spaces where id = p.space_id) || ', ' || coalesce(nullif(d->>'title', ''), '합주') || ' 올 수 있어요?',
    hj.when_ko(d) || coalesce(', ' || nullif(d->>'place', ''), '') || '. 갈 수 있는지 눌러 주세요.', hj.due(hj.at_ko(d))); end if;
  return jsonb_build_object('n', n, 'off', cardinality(l) - n);
end $$;

-- 내 글에 댓글. 이름을 불러서 이미 알림이 가면 또 보내지 않는다
create function hj.push_comment() returns trigger language plpgsql security definer set search_path = '' as $$
declare u uuid;
begin
  begin
    if tg_op = 'DELETE' then delete from public.push_out where kind = 'comment' and key = old.post_id::text and sent_at is null and docs = array[old.id::text]; return null; end if;
    select q.user_id into u from public.posts o join public.people q on q.id = o.person_id and not q.kicked where o.id = new.post_id and o.person_id is distinct from new.person_id;
    if u is not null and u is distinct from auth.uid() and not u = any (hj.called(new.space_id, new.body)) then
      insert into public.push_out(space_id, kind, key, docs, data, to_users, due) values (new.space_id, 'comment', new.post_id::text, array[new.id::text],
        jsonb_build_object('title', '내 글에 댓글이 달렸어요 (' || (select name from public.spaces where id = new.space_id) || ')', 'text', coalesce((select name || ': ' from public.people where id = new.person_id), '') || left(new.body, 160)), array[u], hj.due(null))
      on conflict (space_id, kind, key) where sent_at is null do update set data = excluded.data, docs = excluded.docs, due = excluded.due;
    end if;
  exception when others then raise warning 'push_comment: %', sqlerrm;
  end;
  return null;
end $$;
create trigger push_comment after insert or delete on public.comments for each row execute function hj.push_comment();

-- 공연 날짜, 시작, 장소가 바뀌면 같이 하는 밴드까지. 보내기 전에 되돌리면 없던 일
create function hj.push_gig() returns trigger language plpgsql security definer set search_path = '' as $$
declare s uuid; w jsonb; x jsonb;
begin
  begin
    if tg_op = 'DELETE' then delete from public.push_out where kind = 'gig' and key = old.id and docs = array[old.space_id || '/' || old.id] and sent_at is null; return null; end if;
    w := jsonb_build_array(old.data->'date', old.data->'start', coalesce(old.data->'venue', '""')); x := jsonb_build_array(new.data->'date', new.data->'start', coalesce(new.data->'venue', '""'));
    if w = x or greatest(hj.at_ko(old.data), hj.at_ko(new.data)) < now() then return null; end if;
    for s in select new.space_id union all select guest from public.gig_guests where space_id = new.space_id and gig_id = new.id loop
      insert into public.push_out as o (space_id, kind, key, docs, data, actor, due) values (s, 'gig', new.id, array[new.space_id || '/' || new.id],
        jsonb_strip_nulls(jsonb_build_object('title', (new.data->>'title') || ', ' || case when w->0 <> x->0 then '날짜가' when w->1 <> x->1 then '시작 시간이' else '장소가' end || ' 바뀌었어요',
          'text', hj.when_ko(new.data) || coalesce(', ' || nullif(new.data->>'venue', ''), ''), 'was', w,
          'band', case when s = new.space_id and jsonb_typeof(new.data->'bands') = 'array' then (select string_agg(b, '+') from jsonb_array_elements_text(new.data->'bands') b) end)), auth.uid(), hj.due(hj.at_ko(new.data)))
      on conflict (space_id, kind, key) where sent_at is null do update set data = excluded.data || jsonb_build_object('was', o.data->'was'), due = excluded.due, actor = excluded.actor;
      delete from public.push_out where space_id = s and kind = 'gig' and key = new.id and sent_at is null and data->'was' = x;
    end loop;
  exception when others then raise warning 'push_gig: %', sqlerrm;
  end;
  return null;
end $$;
create trigger push_gig_upd after update on public.docs for each row when (new.col = 'gigs' and old.data is distinct from new.data) execute function hj.push_gig();
create trigger push_gig_del after delete on public.docs for each row when (old.col = 'gigs') execute function hj.push_gig();

-- 공연 팀 이름표는 '밴드 id:하위 팀 이름'. 하위 팀이 없으면 뒤가 비어 있다
create function hj.team_users(k text, lead boolean) returns uuid[] language sql stable set search_path = '' as $$
  select coalesce(array_agg(q.user_id), '{}') from public.people q where q.space_id = hj.pid(split_part(k, ':', 1)) and not q.kicked and q.user_id is not null
  and case when substr(k, 38) = '' then not lead or q.role <> 'member' else exists (select 1 from public.docs b, jsonb_array_elements(case when jsonb_typeof(b.data->'members') = 'array' then b.data->'members' else '[]'::jsonb end) m
    where b.space_id = q.space_id and b.col = 'bands' and b.data->>'name' = substr(k, 38) and m->>'name' = q.name) end $$;
create function hj.only_mine(o jsonb, pre text) returns jsonb language sql immutable set search_path = '' as $$
  select coalesce(jsonb_object_agg(k, v), '{}'::jsonb) from jsonb_each(case when jsonb_typeof(o) = 'object' then o else '{}'::jsonb end) t(k, v) where starts_with(k, pre) $$;
revoke all on function hj.push_comment(), hj.push_gig(), hj.team_users(text,boolean), hj.only_mine(jsonb,text) from public;

-- ok: 팀 확인, seen: 바뀐 차례 봤어요, ann: 순서 알리기, now: 당일 진행, ask: 확인 안 한 팀 다시 부르기
create function public.hj_gig_mark(p_token text, p_id text, p_act text, p_data jsonb) returns jsonb language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); sp uuid := p.space_id; g text := p_id; d jsonb; k text := p_data->>'k'; m jsonb; w jsonb; v text; n int := 0; host boolean := p_id not like 'x:%'; day date;
begin
  if not host then sp := hj.pid(split_part(p_id, ':', 2)); g := substr(p_id, 40);
    if not exists (select 1 from public.gig_guests where space_id = sp and gig_id = g and guest = p.space_id) then raise exception 'gone'; end if; end if;
  select data into d from public.docs where space_id = sp and col = 'gigs' and id = g for update;
  if d is null then raise exception 'gone'; end if;
  if p_act in ('ok','seen') then
    if k is null or char_length(k) > 80 or not starts_with(k, p.space_id || ':') then raise exception 'not_yours'; end if;
    if p_act = 'ok' then
      if p.role = 'member' and (substr(k, 38) = '' or p.user_id <> all (hj.team_users(k, true))) then raise exception 'not_yours'; end if;
      m := jsonb_build_object('at', (extract(epoch from now()) * 1000)::bigint, 'by', p.name, 'sig', left(p_data->>'sig', 40), 'need', left(btrim(coalesce(p_data->>'need', '')), 120), 'who', left(coalesce(p_data->>'who', ''), 120));
      d := jsonb_set(d, '{ok}', coalesce(d->'ok', '{}'::jsonb) || jsonb_build_object(k, m));
    else
      d := jsonb_set(d, '{seen}', coalesce(d->'seen', '{}'::jsonb) || jsonb_build_object(k, coalesce(d->'seen'->k, '{}'::jsonb) || jsonb_build_object(p.id::text, coalesce(d->'ann'->'at', '0'::jsonb))));
    end if;
  else
    if not host then raise exception 'not_allowed'; end if;
    if p.role = 'member' then raise exception 'admin_only'; end if;
    if p_act = 'ann' then
      m := p_data->'m';
      if jsonb_typeof(m) is distinct from 'object' or (select count(*) from jsonb_object_keys(m)) > 60 then raise exception 'invalid_argument'; end if;
      select coalesce(jsonb_object_agg(e.key, left(e.value, 80)), '{}'::jsonb) into m from jsonb_each_text(m) e where char_length(e.key) between 37 and 80
        and (hj.pid(split_part(e.key, ':', 1)) = sp or exists (select 1 from public.gig_guests x where x.space_id = sp and x.gig_id = g and x.guest = hj.pid(split_part(e.key, ':', 1))));
      w := d->'ann'->'m';
      for k, v in select * from jsonb_each_text(m) loop
        if w is null or w->>k is distinct from v then n := n + 1;
          perform hj.push_put(hj.pid(split_part(k, ':', 1)), 'turn', 'ann:' || g || ':' || k, hj.team_users(k, false), (d->>'title') || case when w->>k is null then ', 우리 차례가 나왔어요' else ', 우리 차례가 바뀌었어요' end, coalesce((w->>k) || ' → ', '') || v, hj.due(hj.at_ko(d)));
        end if;
      end loop;
      d := jsonb_set(d, '{ann}', jsonb_build_object('at', (extract(epoch from now()) * 1000)::bigint, 'm', m, 'prev', coalesce(w, '{}'::jsonb)));
    elsif p_act = 'now' then
      delete from public.push_out where kind = 'turn' and sent_at is null and starts_with(key, 'soon:' || sp || '/' || g || ':');
      if coalesce((p_data->>'i')::int, -1) < 0 then d := d - 'now';
      else
        day := (now() at time zone 'Asia/Seoul')::date;
        if (d->>'date')::date not in (day, day - 1) then raise exception 'not_today'; end if;
        d := jsonb_set(d, '{now}', jsonb_build_object('i', (p_data->>'i')::int, 'k', left(k, 80), 'at', (extract(epoch from now()) * 1000)::bigint));
        k := p_data->'n'->>'k';
        if k is not null and (hj.pid(split_part(k, ':', 1)) = sp or exists (select 1 from public.gig_guests x where x.space_id = sp and x.gig_id = g and x.guest = hj.pid(split_part(k, ':', 1)))) then
          perform hj.push_put(hj.pid(split_part(k, ':', 1)), 'turn', 'soon:' || sp || '/' || g || ':' || (p_data->>'i'), hj.team_users(k, false), '곧 우리 차례예요', p_data->'n'->>'t', now()); end if;
      end if;
    elsif p_act = 'ask' then
      for k in select distinct x from jsonb_array_elements_text(p_data->'k') x limit 60 loop
        if (hj.pid(split_part(k, ':', 1)) = sp or exists (select 1 from public.gig_guests x where x.space_id = sp and x.gig_id = g and x.guest = hj.pid(split_part(k, ':', 1))))
          and not exists (select 1 from public.push_out where kind = 'turn' and key = 'ok:' || sp || '/' || g || ':' || k and due > now() - interval '20 hours') then
          n := n + 1; perform hj.push_put(hj.pid(split_part(k, ':', 1)), 'turn', 'ok:' || sp || '/' || g || ':' || k, hj.team_users(k, true), (d->>'title') || ', 팀 확인해 주세요', coalesce(nullif(substr(k, 38), '') || ': ', '') || '곡이랑 준비물이 맞는지 공연 탭에서 눌러 주세요.', hj.due(hj.at_ko(d)));
        end if;
      end loop;
      return jsonb_build_object('n', n);
    else raise exception 'invalid_argument'; end if;
  end if;
  update public.docs set data = d, updated_at = now() where space_id = sp and col = 'gigs' and id = g;
  return jsonb_build_object('n', n);
end $$;
revoke all on function public.hj_ask(text,text), public.hj_gig_mark(text,text,text,jsonb) from public, anon;
grant execute on function public.hj_ask(text,text), public.hj_gig_mark(text,text,text,jsonb) to authenticated;

-- 초대받은 밴드에는 자기 팀 확인과 차례만 보인다
create or replace function hj.gig_visits(me uuid) returns jsonb language sql stable set search_path = '' as $$
  select coalesce(jsonb_object_agg('x:' || x.space_id || ':' || x.gig_id, jsonb_strip_nulls(jsonb_build_object('now', d.data->'now', 'ann', case when d.data ? 'ann' then jsonb_build_object('at', d.data->'ann'->'at', 'm', hj.only_mine(d.data->'ann'->'m', me || ':'), 'prev', hj.only_mine(d.data->'ann'->'prev', me || ':')) end))
    || jsonb_build_object('ok', hj.only_mine(d.data->'ok', me || ':'), 'seen', hj.only_mine(d.data->'seen', me || ':'), 'host', s.name, 'title', d.data->'title', 'date', d.data->'date', 'start', d.data->'start', 'venue', d.data->'venue', 'limit', d.data->'limit', 'bands', '["all"]'::jsonb,
    'guests', hj.gig_guest_names(x.space_id, x.gig_id), 'todo', coalesce(d.data->'todo', '[]'::jsonb),
    'items', coalesce((select jsonb_agg(case
        when i ? 'song' then jsonb_build_object('id', i->'id', 'gs', x.space_id, 'title', i->'title', 'sec', i->'sec', 'gn', s.name, 'x', hj.gig_song(x.space_id, i->>'song'))
        when i ? 'sid' then i || jsonb_build_object('x', hj.gig_song(x2.guest, i->>'sid'), 'gn', coalesce(s2.name, i->>'gn'))
        else i end order by n)
      from jsonb_array_elements(case when jsonb_typeof(d.data->'items') = 'array' then d.data->'items' else '[]'::jsonb end) with ordinality t(i, n)
      left join public.gig_guests x2 on x2.space_id = x.space_id and x2.gig_id = x.gig_id and x2.guest::text = i->>'gs' left join public.spaces s2 on s2.id = x2.guest
      where not (i ? 'song') or exists (select 1 from public.docs z where z.space_id = x.space_id and z.col = 'songs' and z.id = i->>'song')), '[]'::jsonb))), '{}'::jsonb)
  from public.gig_guests x join public.spaces s on s.id = x.space_id join public.docs d on d.space_id = x.space_id and d.col = 'gigs' and d.id = x.gig_id where x.guest = me $$;
