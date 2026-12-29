-- 알림(웹 푸시): 새 일정, 바뀐 일정, 취소, 새 공지, 전날 저녁. 켠 기기에만 가고, 만든 본인한테는 안 간다.
create table public.pushes(
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  endpoint text not null unique check (char_length(endpoint) < 1000 and endpoint ~ '^https://(fcm[.]googleapis[.]com|[a-z0-9-]+[.]push[.]apple[.]com|[a-z0-9.-]+[.]push[.]services[.]mozilla[.]com|[a-z0-9.-]+[.]notify[.]windows[.]com)/'),
  p256dh text not null check (p256dh ~ '^[A-Za-z0-9_-]{80,100}$'),
  auth text not null check (auth ~ '^[A-Za-z0-9_-]{16,40}$'),
  created_at timestamptz not null default now());
create index pushes_user on public.pushes(user_id, created_at);
-- 서버 함수 push가 처음 돌 때 스스로 만들어 넣는 열쇠 한 쌍
create table public.push_key(one boolean primary key default true check (one), pub text not null, priv jsonb not null);
create table public.push_out(
  id bigint generated always as identity primary key,
  space_id uuid not null references public.spaces(id) on delete cascade,
  kind text not null check (kind in ('new','change','cancel','notice','eve','mention')),
  key text not null,
  docs text[] not null,
  data jsonb not null,
  actor uuid,
  to_users uuid[], -- 있으면 이 사람들한테만
  due timestamptz not null,
  sent_at timestamptz);
create unique index push_out_wait on public.push_out(space_id, kind, key) where sent_at is null;
create index push_out_due on public.push_out(due) where sent_at is null;
alter table public.pushes enable row level security;
alter table public.push_key enable row level security;
alter table public.push_out enable row level security;
revoke all on public.pushes, public.push_key, public.push_out from public, anon, authenticated;

create function hj.at_ko(d jsonb) returns timestamptz language sql immutable set search_path = '' as $$
  select ((d->>'date') || ' ' || (d->>'start'))::timestamp at time zone 'Asia/Seoul' $$;
create function hj.when_ko(d jsonb) returns text language sql immutable set search_path = '' as $$
  select extract(month from x)::int || '월 ' || extract(day from x)::int || '일(' || substr('일월화수목금토', extract(dow from x)::int + 1, 1) || ') '
    || case when extract(hour from x) < 12 then '오전 ' else '오후 ' end || (extract(hour from x)::int + 11) % 12 + 1 || '시'
    || case when extract(minute from x) > 0 then ' ' || extract(minute from x)::int || '분' else '' end
  from (select ((d->>'date') || ' ' || (d->>'start'))::timestamp x) t $$;
-- 밤 11시~아침 8시에 생긴 건 아침 8시에. 12시간 안에 시작하는 일정이면 바로.
create function hj.due(soon timestamptz) returns timestamptz language sql stable set search_path = '' as $$
  select case when soon < now() + interval '12 hours' then now() + interval '50 seconds'
    when extract(hour from n) = 23 then (date_trunc('day', n) + interval '32 hours') at time zone 'Asia/Seoul'
    when extract(hour from n) < 8 then (date_trunc('day', n) + interval '8 hours') at time zone 'Asia/Seoul'
    else now() + interval '50 seconds' end from (select now() at time zone 'Asia/Seoul' n) t $$;

-- 50초 모았다가 보낸다. 그사이 되돌리면 없던 일이 되고, 매주 반복은 하나로 묶인다.
create function hj.push_doc() returns trigger language plpgsql security definer set search_path = '' as $$
declare d jsonb := case when tg_op = 'DELETE' then old.data else new.data end; sp uuid := case when tg_op = 'DELETE' then old.space_id else new.space_id end;
  i text := case when tg_op = 'DELETE' then old.id else new.id end; k text; w text; at timestamptz;
begin
  begin
    if (case when tg_op = 'DELETE' then old.col else new.col end) = 'notices' then
      if tg_op = 'INSERT' then insert into public.push_out(space_id, kind, key, docs, data, actor, due) values (sp, 'notice', i, array[i], jsonb_build_object('text', left(d->>'text', 200)), auth.uid(), hj.due(null)) on conflict do nothing;
      elsif tg_op = 'DELETE' then delete from public.push_out where space_id = sp and kind = 'notice' and key = i and sent_at is null;
      else update public.push_out set data = jsonb_build_object('text', left(d->>'text', 200)) where space_id = sp and kind = 'notice' and key = i and sent_at is null; end if;
      return null;
    end if;
    if not exists (select 1 from public.spaces where id = sp) then return null; end if;
    if tg_op = 'UPDATE' and (old.data->'date', old.data->'start', old.data->'end', old.data->'place') is not distinct from (d->'date', d->'start', d->'end', d->'place') then return null; end if;
    k := coalesce(nullif(d->>'rep', ''), i); at := hj.at_ko(d);
    if tg_op = 'UPDATE' then
      update public.push_out set data = d, due = hj.due(at) where space_id = sp and kind = 'new' and key = k and sent_at is null and docs = array[i];
      if found or exists (select 1 from public.push_out where space_id = sp and kind = 'new' and key = k and sent_at is null and i = any(docs)) then return null; end if;
    elsif tg_op = 'INSERT' then
      update public.push_out set docs = array_remove(docs, i) where space_id = sp and kind = 'cancel' and key = k and sent_at is null and i = any(docs);
      if found then delete from public.push_out where space_id = sp and sent_at is null and docs = '{}'; return null; end if;
    else
      delete from public.push_out where space_id = sp and kind = 'change' and sent_at is null and docs = array[i];
      update public.push_out set docs = array_remove(docs, i) where space_id = sp and kind = 'new' and key = k and sent_at is null and i = any(docs);
      if found then delete from public.push_out where space_id = sp and sent_at is null and docs = '{}'; return null; end if;
    end if;
    if at < now() then return null; end if;
    w := case tg_op when 'INSERT' then 'new' when 'UPDATE' then 'change' else 'cancel' end;
    insert into public.push_out as o (space_id, kind, key, docs, data, actor, due) values (sp, w, k, array[i], d, auth.uid(), hj.due(at))
    on conflict (space_id, kind, key) where sent_at is null do update set due = excluded.due,
      docs = case when i = any(o.docs) then o.docs else o.docs || i end,
      data = case when o.docs = array[i] or excluded.data->>'date' < o.data->>'date' then excluded.data else o.data end,
      actor = case when o.actor is not distinct from excluded.actor then o.actor end;
  exception when others then raise warning 'push_doc: %', sqlerrm; -- 알림 때문에 저장이 막히면 안 된다
  end;
  return null;
end $$;
create trigger push_ins after insert on public.docs for each row when (new.col in ('events','notices')) execute function hj.push_doc();
create trigger push_upd after update on public.docs for each row when (new.col in ('events','notices') and old.data is distinct from new.data) execute function hj.push_doc();
create trigger push_del after delete on public.docs for each row when (old.col in ('events','notices')) execute function hj.push_doc();

-- 내일 일정. 저녁 7시에 한 번
create function hj.push_eve() returns void language sql security definer set search_path = '' as $$
  insert into public.push_out(space_id, kind, key, docs, data, due)
  select d.space_id, 'eve', d.id, array[d.id], d.data, now() from public.docs d
  where d.col = 'events' and d.data->>'date' = to_char((now() at time zone 'Asia/Seoul') + interval '1 day', 'YYYY-MM-DD')
  and not exists (select 1 from public.push_out o where o.space_id = d.space_id and o.kind = 'eve' and o.key = d.id and o.due > now() - interval '20 hours') on conflict do nothing $$;

-- 이 일정에 끼는 사람들 (밴드 전체 'all', 팀, 'a+b')
create function hj.push_to(sp uuid, d jsonb, skip_no boolean) returns table(u uuid) language sql stable set search_path = '' as $$
  select distinct q.user_id from public.people q where q.space_id = sp and not q.kicked and q.user_id is not null
  and (d->>'band' is null or 'all' = any (string_to_array(d->>'band', '+')) or exists (
    select 1 from public.docs b, jsonb_array_elements(case when jsonb_typeof(b.data->'members') = 'array' then b.data->'members' else '[]'::jsonb end) m
    where b.space_id = sp and b.col = 'bands' and b.id = any (string_to_array(d->>'band', '+')) and m->>'name' = q.name))
  -- 참석은 명단 id로 적힌다. 명단에 없는 사람은 자기 id
  and not (skip_no and (coalesce(d->'att'->>q.id::text = 'no', false) or exists (
    select 1 from public.docs b, jsonb_array_elements(case when jsonb_typeof(b.data->'members') = 'array' then b.data->'members' else '[]'::jsonb end) m
    where b.space_id = sp and b.col = 'bands' and m->>'name' = q.name and d->'att'->>(m->>'id') = 'no'))) $$;

-- 서버 함수 push만 부른다. 보낼 것을 꺼내면서 보냈다고 적는다.
create function public.hj_push_claim() returns jsonb language plpgsql security definer set search_path = '' as $$
declare r jsonb;
begin
  delete from public.push_out where sent_at < now() - interval '3 days';
  with c as (
    update public.push_out set sent_at = now() where id in (select id from public.push_out where sent_at is null and due <= now() order by due limit 40 for update skip locked)
    returning *),
  t as (
    select c.*, s.name as team, coalesce(nullif(c.data->>'title', ''), '합주') as what,
      case when c.kind not in ('notice','mention') then hj.when_ko(c.data) || coalesce(', ' || nullif(c.data->>'place', ''), '') || case when cardinality(c.docs) > 1 then ' 외 ' || cardinality(c.docs) - 1 || '번' else '' end end as line
    from c join public.spaces s on s.id = c.space_id
    where case when c.kind in ('notice','mention') then true else hj.at_ko(c.data) > now() end)
  select jsonb_agg(jsonb_build_object('id', p.id, 'endpoint', p.endpoint, 'p256dh', p.p256dh, 'auth', p.auth, 'msg', jsonb_build_object(
    't', left(case t.kind when 'new' then t.team || ', ' || t.what || ' 잡혔어요' when 'change' then t.team || ', ' || t.what || ' 일정이 바뀌었어요' when 'cancel' then t.team || ', ' || t.what || ' 취소됐어요'
      when 'mention' then coalesce(t.data->>'by', '누가') || '님이 나를 불렀어요 (' || t.team || ')' when 'eve' then '내일 ' || t.team || ' ' || t.what || ' 있어요' else t.team || ' 공지' end, 80),
    'b', left(coalesce(t.line, t.data->>'text'), 200), 's', t.space_id, 'g', t.space_id || '/' || t.key))) into r
  from t cross join lateral (select w.u from hj.push_to(t.space_id, t.data, t.kind = 'eve') w where t.to_users is null or w.u = any (t.to_users)) x join public.pushes p on p.user_id = x.u
  where x.u is distinct from t.actor;
  return coalesce(r, '[]'::jsonb);
end $$;
create function public.hj_push_drop(p_ids uuid[]) returns void language sql security definer set search_path = '' as $$ delete from public.pushes where id = any(p_ids) $$;
create function public.hj_push_key(p_pub text, p_priv jsonb) returns jsonb language plpgsql security definer set search_path = '' as $$
begin
  if p_pub is not null then insert into public.push_key(pub, priv) values (p_pub, p_priv) on conflict do nothing; end if;
  return (select jsonb_build_object('pub', pub, 'priv', priv) from public.push_key);
end $$;
revoke all on function public.hj_push_claim(), public.hj_push_drop(uuid[]), public.hj_push_key(text,jsonb) from public, anon, authenticated;
do $$ begin if exists (select 1 from pg_roles where rolname = 'service_role') then
  grant execute on function public.hj_push_claim(), public.hj_push_drop(uuid[]), public.hj_push_key(text,jsonb) to service_role; end if; end $$;

-- 앱이 부르는 것: 공개 열쇠 받기, 이 기기 켜기, 끄기
create function public.hj_push_pub() returns text language plpgsql stable security definer set search_path = '' as $$
begin if auth.uid() is null then raise exception 'login'; end if; return (select pub from public.push_key); end $$;
create function public.hj_push_on(p_data jsonb) returns void language plpgsql security definer set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  insert into public.pushes(user_id, endpoint, p256dh, auth) values (u, p_data->>'endpoint', p_data->>'p256dh', p_data->>'auth')
  on conflict (endpoint) do update set user_id = u, p256dh = excluded.p256dh, auth = excluded.auth;
  delete from public.pushes where user_id = u and id not in (select id from public.pushes where user_id = u order by created_at desc limit 8);
end $$;
create function public.hj_push_off(p_val text) returns void language plpgsql security definer set search_path = '' as $$
begin if auth.uid() is null then raise exception 'login'; end if; delete from public.pushes where endpoint = p_val and user_id = auth.uid(); end $$;
revoke all on function public.hj_push_pub(), public.hj_push_on(jsonb), public.hj_push_off(text) from public, anon;
grant execute on function public.hj_push_pub(), public.hj_push_on(jsonb), public.hj_push_off(text) to authenticated;
revoke all on function hj.push_doc(), hj.push_eve(), hj.push_to(uuid,jsonb,boolean), hj.at_ko(jsonb), hj.when_ko(jsonb), hj.due(timestamptz) from public;
