-- 공개 범위는 '내 밴드만'과 '모두' 둘. 전에 '나만'이던 항목(scope에 없음)은 본인이 고를 때까지 계속 안 보인다.
-- 숨기기(사람, 밴드), 팔로우, 작업물(사진, 음원, 영상, 링크).
alter table public.profiles add column pid uuid not null default gen_random_uuid();
create unique index profiles_pid on public.profiles(pid);

create table hj.hides(
  user_id uuid not null references auth.users(id) on delete cascade,
  target uuid references auth.users(id) on delete cascade,
  space_id uuid references public.spaces(id) on delete cascade,
  at timestamptz not null default now(),
  check ((target is null) <> (space_id is null)), check (target is distinct from user_id),
  unique (user_id, target), unique (user_id, space_id));
create index hides_target on hj.hides(target);
create index hides_space on hj.hides(space_id);
create table hj.follows(
  user_id uuid not null references auth.users(id) on delete cascade,
  target uuid not null references auth.users(id) on delete cascade,
  at timestamptz not null default now(),
  primary key (user_id, target), check (user_id <> target));
create index follows_target on hj.follows(target);
create table hj.works(
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  kind text not null check (kind in ('photo','audio','video','link')),
  title text not null check (char_length(title) between 1 and 60),
  body text not null default '' check (char_length(body) <= 500),
  scope text not null check (scope in ('band','all')),
  path text unique, mime text, size bigint not null default 0, link text check (char_length(link) <= 500),
  ready boolean not null default false,
  at timestamptz not null default now());
create index works_user on hj.works(user_id, at desc);
-- 행은 지웠는데 파일이 남은 것. 올린 사람 앱이 다음에 열릴 때 지운다
create table hj.trash(path text primary key, user_id uuid not null references auth.users(id) on delete cascade);
create index trash_user on hj.trash(user_id);
-- 이번 달에 파일을 얼마나 내보냈는지. 무료 한도를 넘으면 일정까지 멈출 수 있어서 그 전에 파일만 멈춘다
create table hj.meter(month date primary key, bytes bigint not null default 0);
alter table hj.hides enable row level security;
alter table hj.follows enable row level security;
alter table hj.works enable row level security;
alter table hj.trash enable row level security;
alter table hj.meter enable row level security;
revoke all on hj.hides, hj.follows, hj.works, hj.trash, hj.meter from public, anon, authenticated;

-- o가 v한테 숨겼나: 그 사람을 숨김, 그 사람이 있는 밴드를 숨김, 차단
create function hj.hid(o uuid, v uuid) returns boolean language sql stable set search_path = '' as $$
  select o <> v and (exists (select 1 from hj.hides h where h.user_id = o and h.target = v)
    or exists (select 1 from hj.hides h join public.people q on q.space_id = h.space_id and q.user_id = v and not q.kicked where h.user_id = o)
    or exists (select 1 from hj.blocks b where b.user_id = o and b.target = v)) $$;
create function hj.mates(a uuid, b uuid) returns boolean language sql stable set search_path = '' as $$
  select exists (select 1 from public.people x join public.people y on y.space_id = x.space_id where x.user_id = a and y.user_id = b and not x.kicked and not y.kicked) $$;
-- v가 o의 이 범위를 볼 수 있나
create function hj.sees(v uuid, o uuid, s text) returns boolean language sql stable set search_path = '' as $$
  select o = v or (not hj.hid(o, v) and not exists (select 1 from hj.blocks where user_id = v and target = o) and (s = 'all' or hj.mates(o, v))) $$;
create function hj.maker_u(u uuid) returns boolean language sql stable set search_path = '' as $$ select exists (select 1 from hj.makers where user_id = u) $$;
create function hj.used(u uuid) returns bigint language plpgsql stable security definer set search_path = '' as $$
declare n bigint;
begin
  if to_regclass('storage.objects') is null then return 0; end if;
  select coalesce(sum((metadata->>'size')::bigint), 0) into n from storage.objects where bucket_id = 'works' and (u is null or name like u::text || '/%');
  return n;
end $$;
create function hj.card(u uuid) returns jsonb language sql stable set search_path = '' as $$
  select jsonb_build_object('pid', pid, 'name', name, 'photo', photo) from public.profiles where user_id = u $$;
create function hj.work_json(w hj.works, v uuid) returns jsonb language sql stable set search_path = '' as $$
  select jsonb_build_object('id', w.id, 'kind', w.kind, 'title', w.title, 'body', w.body, 'path', w.path, 'size', w.size, 'link', w.link, 'at', w.at, 'by', hj.card(w.user_id), 'mine', w.user_id = v)
    || case when w.user_id = v then jsonb_build_object('scope', w.scope) else '{}'::jsonb end $$;
revoke all on function hj.hid(uuid,uuid), hj.mates(uuid,uuid), hj.sees(uuid,uuid,text), hj.maker_u(uuid), hj.used(uuid), hj.card(uuid), hj.work_json(hj.works,uuid) from public, anon, authenticated;

-- 파일 저장소 규칙에서 부른다. 볼 수 있는 파일인지, 올리기로 예약한 파일인지
create function public.hj_work_ok(p_path text) returns boolean language sql stable security definer set search_path = '' as $$
  select coalesce((select bytes from hj.meter where month = date_trunc('month', now())::date), 0) < 3500000000
    and exists (select 1 from hj.works w where w.path = p_path and w.ready and (hj.sees(auth.uid(), w.user_id, w.scope) or (hj.maker_u(auth.uid()) and exists (select 1 from hj.reports r where r.kind = 'work' and r.item = w.id)))) $$;
create function public.hj_work_put(p_path text) returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from hj.works w where w.path = p_path and w.user_id = auth.uid() and not w.ready and w.at > now() - interval '1 hour') $$;
revoke all on function public.hj_work_ok(text), public.hj_work_put(text) from public, anon;
grant execute on function public.hj_work_ok(text), public.hj_work_put(text) to authenticated;

create function public.hj_my(p_act text, p_id text default '', p_data jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
declare u uuid := auth.uid(); i uuid := hj.pid(p_id); t uuid; w hj.works; f public.profiles; n bigint; k text := p_data->>'kind'; x text; o jsonb;
begin
  if u is null then raise exception 'login'; end if;
  select * into f from public.profiles where user_id = u;
  if f.user_id is null then raise exception 'no_access'; end if;
  if p_act in ('who','follow','unfollow','drop','block','unblock','hide','show') and not (p_act in ('hide','show') and k = 'band') then
    if p_data ? 'person' then
      select q.user_id into t from public.people q where q.id = hj.pid(p_data->>'person') and not q.kicked and exists (select 1 from public.people m where m.space_id = q.space_id and m.user_id = u and not m.kicked);
    elsif p_data ? 'me' then t := u;
    else select user_id into t from public.profiles where pid = i; end if;
    if t is null then raise exception 'gone'; end if;
  end if;
  if p_act in ('follow','new') and not exists (select 1 from hj.agrees where user_id = u and ver >= 2) then raise exception 'need_terms'; end if;

  if p_act = 'start' then
    delete from hj.trash z where z.user_id = u and hj.used(u) = 0;
    return jsonb_build_object('ver', coalesce((select ver from hj.agrees where user_id = u), 0), 'pid', f.pid,
      'trash', coalesce((select jsonb_agg(path) from hj.trash where user_id = u), '[]'::jsonb));
  elsif p_act = 'ok' then
    insert into hj.agrees(user_id, ver) values (u, 2) on conflict (user_id) do update set ver = 2, at = now();
    if jsonb_typeof(p_data->'scope') = 'object' then
      update public.profiles set scope = scope || (select coalesce(jsonb_object_agg(a, b), '{}'::jsonb) from jsonb_each_text(p_data->'scope') e(a, b) where a in ('info','phone','instagram') and b in ('band','all')) where user_id = u returning scope into o;
    end if;
    return jsonb_build_object('scope', coalesce(o, f.scope));
  elsif p_act = 'who' then
    if t <> u and not hj.mates(t, u) and not exists (select 1 from hj.follows where user_id in (t, u) and target in (t, u))
      and not exists (select 1 from public.profiles q where q.user_id = t and 'all' in (select value from jsonb_each_text(q.scope)))
      and not exists (select 1 from hj.works where user_id = t and ready and scope = 'all') then raise exception 'gone'; end if;
    return hj.card(t) || jsonb_build_object('me', t = u,
      'info', case when t = u then hj.shown(f.details, f.scope, false) when hj.sees(u, t, 'all') then (select hj.shown(details, scope, not hj.mates(t, u)) from public.profiles where user_id = t) else '{}'::jsonb end,
      'follow', exists (select 1 from hj.follows where user_id = u and target = t),
      'blocked', exists (select 1 from hj.blocks where user_id = u and target = t),
      'hidden', exists (select 1 from hj.hides where user_id = u and target = t),
      'to', (select count(*) from hj.follows where user_id = t), 'by', (select count(*) from hj.follows where target = t),
      'works', coalesce((select jsonb_agg(hj.work_json(y, u) order by y.at desc) from (select * from hj.works a where a.user_id = t and a.ready and hj.sees(u, t, a.scope) order by a.at desc limit 60) y), '[]'::jsonb))
      || case when t = u then jsonb_build_object('used', hj.used(u)) else '{}'::jsonb end;
  elsif p_act = 'follow' then
    if t = u then raise exception 'not_allowed'; end if;
    if hj.hid(t, u) or exists (select 1 from hj.blocks where user_id = u and target = t)
      or not (hj.mates(t, u) or exists (select 1 from public.profiles q where q.user_id = t and 'all' in (select value from jsonb_each_text(q.scope))) or exists (select 1 from hj.works where user_id = t and ready and scope = 'all')) then raise exception 'not_allowed'; end if;
    if (select count(*) from hj.follows where user_id = u) >= 500 then raise exception 'slow_down'; end if;
    insert into hj.follows(user_id, target) values (u, t) on conflict do nothing;
  elsif p_act = 'unfollow' then delete from hj.follows where user_id = u and target = t;
  elsif p_act = 'drop' then delete from hj.follows where user_id = t and target = u;
  elsif p_act = 'block' then
    if t = u then raise exception 'not_allowed'; end if;
    insert into hj.blocks(user_id, target) values (u, t) on conflict do nothing;
  elsif p_act = 'unblock' then delete from hj.blocks where user_id = u and target = t;
  elsif p_act = 'list' then
    if p_id = 'by' then return coalesce((select jsonb_agg(hj.card(a.user_id) || jsonb_build_object('follow', exists (select 1 from hj.follows z where z.user_id = u and z.target = a.user_id)) order by a.at desc) from hj.follows a where a.target = u), '[]'::jsonb); end if;
    return coalesce((select jsonb_agg(hj.card(a.target) || jsonb_build_object('follow', true) order by a.at desc) from hj.follows a where a.user_id = u), '[]'::jsonb);
  elsif p_act = 'hides' then
    return jsonb_build_object(
      'bands', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'name', s.name, 'mine', b.mine, 'on', exists (select 1 from hj.hides where user_id = u and space_id = s.id)) order by b.mine desc, s.name) from (
          select z.id, bool_or(z.mine) as mine from (
            select q.space_id as id, true as mine from public.people q where q.user_id = u and not q.kicked
            union all select g.guest, false from public.gig_guests g join public.people q on q.space_id = g.space_id and q.user_id = u and not q.kicked
            union all select g.space_id, false from public.gig_guests g join public.people q on q.space_id = g.guest and q.user_id = u and not q.kicked
            union all select h.space_id, false from hj.hides h where h.user_id = u and h.space_id is not null) z group by z.id) b join public.spaces s on s.id = b.id), '[]'::jsonb),
      'people', coalesce((select jsonb_agg(hj.card(y.id) || jsonb_build_object('on', y.hid) order by y.hid desc, y.name) from (
          select g.user_id as id, g.name, exists (select 1 from hj.hides where user_id = u and target = g.user_id) as hid from public.profiles g
          where g.user_id <> u and (hj.mates(g.user_id, u) or exists (select 1 from hj.hides where user_id = u and target = g.user_id))) y), '[]'::jsonb));
  elsif p_act in ('hide','show') then
    if k = 'band' then
      if p_act = 'show' then delete from hj.hides where user_id = u and space_id = i;
      else
        if not exists (select 1 from public.people q where q.user_id = u and not q.kicked and (q.space_id = i
            or exists (select 1 from public.gig_guests g where (g.space_id = q.space_id and g.guest = i) or (g.guest = q.space_id and g.space_id = i)))) then raise exception 'not_allowed'; end if;
        insert into hj.hides(user_id, space_id) values (u, i) on conflict do nothing;
      end if;
    elsif p_act = 'show' then delete from hj.hides where user_id = u and target = t;
    else
      if t = u then raise exception 'not_allowed'; end if;
      insert into hj.hides(user_id, target) values (u, t) on conflict do nothing;
      delete from hj.follows where user_id = t and target = u;
    end if;
  elsif p_act = 'feed' then
    return coalesce((select jsonb_agg(hj.work_json(y, u) order by y.at desc) from (
      select a.* from hj.works a where a.ready and (p_data->>'before' is null or a.at < (p_data->>'before')::timestamptz)
        and case when p_id = 'follow' then exists (select 1 from hj.follows z where z.user_id = u and z.target = a.user_id) else a.user_id = u or hj.mates(a.user_id, u) end
        and hj.sees(u, a.user_id, a.scope) order by a.at desc limit 20) y), '[]'::jsonb);
  elsif p_act = 'new' then
    insert into hj.trash(path, user_id) select path, user_id from hj.works where user_id = u and not ready and at < now() - interval '1 hour' and path is not null on conflict do nothing;
    delete from hj.works where user_id = u and not ready and at < now() - interval '1 hour';
    if (select count(*) from hj.works where user_id = u) >= 200 or (select count(*) from hj.works where user_id = u and at > now() - interval '1 day') >= 30 then raise exception 'slow_down'; end if;
    if k = 'link' then
      if coalesce(p_data->>'link', '') !~ '^https://[^\s"''<>]+$' then raise exception 'invalid_argument'; end if;
      insert into hj.works(user_id, kind, title, body, scope, link, ready) values (u, k, btrim(p_data->>'title'), btrim(coalesce(p_data->>'body', '')), p_data->>'scope', p_data->>'link', true) returning * into w;
    else
      n := (p_data->>'size')::bigint; x := p_data->>'ext';
      if n is null or n < 1 or n > 50000000 or x is null or not (k = 'photo' and x = 'jpg' or k = 'audio' and x in ('mp3','m4a','aac','wav','ogg','flac','webm') or k = 'video' and x in ('mp4','mov','webm')) then raise exception 'invalid_argument'; end if;
      if hj.used(u) + n > 150000000 then raise exception 'my_full'; end if;
      if hj.used(null) + n > 900000000 then raise exception 'all_full'; end if;
      insert into hj.works(user_id, kind, title, body, scope, size, mime) values (u, k, btrim(p_data->>'title'), btrim(coalesce(p_data->>'body', '')), p_data->>'scope', n, left(p_data->>'mime', 60)) returning * into w;
      update hj.works set path = u::text || '/' || w.id::text || '.' || x where id = w.id returning * into w;
    end if;
    return jsonb_build_object('id', w.id, 'path', w.path);
  elsif p_act in ('done','edit','del') then
    select * into w from hj.works where id = i and user_id = u for update;
    if w.id is null then raise exception 'gone'; end if;
    if p_act = 'done' then
      select (metadata->>'size')::bigint into n from storage.objects where bucket_id = 'works' and name = w.path;
      if n is null then raise exception 'gone'; end if;
      update hj.works set ready = true, size = n, at = case when ready then at else now() end where id = w.id;
    elsif p_act = 'edit' then update hj.works set title = btrim(p_data->>'title'), body = btrim(coalesce(p_data->>'body', '')), scope = p_data->>'scope' where id = w.id;
    else
      if w.path is not null then insert into hj.trash(path, user_id) values (w.path, u) on conflict do nothing; end if;
      delete from hj.reports where kind = 'work' and item = w.id;
      delete from hj.works where id = w.id;
      return jsonb_build_object('path', w.path);
    end if;
  elsif p_act = 'play' then
    select coalesce(sum(a.size), 0) into n from hj.works a where a.id in (select hj.pid(v) from jsonb_array_elements_text(p_data->'ids') v limit 60) and a.ready and a.path is not null;
    insert into hj.meter as m(month, bytes) values (date_trunc('month', now())::date, n) on conflict (month) do update set bytes = m.bytes + excluded.bytes returning bytes - n into n;
    if n >= 3500000000 then return jsonb_build_object('busy', true); end if;
  elsif p_act = 'purged' then
    delete from hj.trash z where z.user_id = u and not exists (select 1 from storage.objects s where s.bucket_id = 'works' and s.name = z.path);
  else raise exception 'invalid_argument'; end if;
  return '{}'::jsonb;
end $$;
revoke all on function public.hj_my(text,text,jsonb) from public, anon;
grant execute on function public.hj_my(text,text,jsonb) to authenticated;

-- 차단하면 서로 팔로우가 풀린다
create function hj.t_block() returns trigger language plpgsql security definer set search_path = '' as $$
begin delete from hj.follows where (user_id = new.user_id and target = new.target) or (user_id = new.target and target = new.user_id); return null; end $$;
revoke all on function hj.t_block() from public, anon, authenticated;
create trigger t_block after insert on hj.blocks for each row execute function hj.t_block();

-- 다른 밴드 사람 찾기: 숨기거나 차단한 사이면 안 나온다. 상세 정보나 작업물을 '모두'로 연 사람만
create or replace function public.hj_find(p_name text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare q text := btrim(p_name); u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  if q is null or char_length(q) not between 1 and 40 then return '[]'::jsonb; end if;
  return coalesce((select jsonb_agg(jsonb_build_object('name', x.name, 'info', x.i, 'pid', x.pid, 'photo', x.photo) order by x.name) from (
    select f.name, f.pid, f.photo, hj.shown(f.details, f.scope, true) as i, exists (select 1 from hj.works w where w.user_id = f.user_id and w.ready and w.scope = 'all') as w from public.profiles f
    where (f.name = q or (f.scope->>'info' = 'all' and f.details->>'fullName' = q)) and hj.sees(u, f.user_id, 'all') limit 50) x where x.i <> '{}'::jsonb or x.w), '[]'::jsonb);
end $$;

-- 밴드 명단의 상세 정보도 숨긴 사람한테는 빈 칸으로 나간다
create or replace function public.hj_load(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); s public.spaces;
begin
  select * into s from public.spaces where id = p.space_id;
  return jsonb_build_object('team', s.name, 'topic', s.id, 'code', case when p.role <> 'member' then s.code end,
    'me', jsonb_build_object('id', p.id, 'name', p.name, 'role', p.role, 'maker', hj.maker(p)),
    'people', (select jsonb_agg(jsonb_build_object('id', q.id, 'name', q.name, 'role', q.role, 'maker', hj.maker(q), 'part', q.part, 'photo', f.photo)
      || case when f.user_id is not null then jsonb_build_object('info', case when hj.hid(f.user_id, p.user_id) then '{}'::jsonb else hj.shown(f.details, f.scope, false) end) else '{}'::jsonb end order by q.joined_at)
      from public.people q left join public.profiles f on f.user_id = q.user_id where q.space_id = s.id and not q.kicked),
    'board', greatest((select max(created_at) from public.posts where space_id = s.id and person_id is distinct from p.id), (select max(created_at) from public.comments where space_id = s.id and person_id is distinct from p.id)),
    'own', coalesce((select jsonb_agg(col || '/' || id) from public.docs where space_id = s.id and created_by = p.id), '[]'::jsonb),
    'docs', coalesce((select jsonb_object_agg(col, items) from (select col, jsonb_object_agg(id, data) items from public.docs where space_id = s.id group by col) t), '{}'::jsonb))
    || hj.gig_host(s.id) || jsonb_build_object('visits', hj.gig_visits(s.id));
end $$;

-- 작업물 신고. 여러 밴드에 걸친 것이라 앱 만든 사람만 처리한다
alter table hj.reports drop constraint reports_kind_check;
alter table hj.reports add constraint reports_kind_check check (kind in ('post','comment','person','work'));
alter table hj.reports drop constraint reports_why_check;
alter table hj.reports add constraint reports_why_check check (why in ('bully','sexual','private','spam','copy','etc'));
create or replace function hj.my_reports(p public.people) returns setof hj.reports language sql stable set search_path = '' as $$
  select r.* from hj.reports r left join public.people t on t.id = r.person_id left join hj.works w on r.kind = 'work' and w.id = r.item
  where ((r.kind <> 'work' and r.space_id = p.space_id and p.role <> 'member') or exists (select 1 from hj.makers where user_id = p.user_id))
    and t.user_id is distinct from p.user_id and w.user_id is distinct from p.user_id $$;
create or replace function public.hj_safe(p_token text, p_act text, p_id text default '', p_data jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); i uuid := hj.pid(p_id); t public.people; r hj.reports; k text := p_data->>'kind'; b text := '';
begin
  if p_act = 'load' then
    return jsonb_build_object('agree', exists (select 1 from hj.agrees where user_id = p.user_id and ver >= 1),
      'blocks', coalesce((select jsonb_agg(jsonb_build_object('id', q.id, 'name', q.name, 'here', not q.kicked)) from hj.blocks x join public.people q on q.user_id = x.target where x.user_id = p.user_id and q.space_id = p.space_id), '[]'::jsonb),
      'n', (select count(*) from hj.my_reports(p)));
  elsif p_act = 'agree' then
    insert into hj.agrees(user_id, ver) values (p.user_id, 1) on conflict (user_id) do nothing;
  elsif p_act = 'report' then
    if k = 'post' then select o.body, o.person_id into b, t.id from public.posts o where o.id = i and o.space_id = p.space_id;
    elsif k = 'comment' then select c.body, c.person_id into b, t.id from public.comments c where c.id = i and c.space_id = p.space_id;
    elsif k = 'work' then select w.title || case when w.body = '' then '' else E'\n' || w.body end, null::uuid into b, t.id from hj.works w where w.id = i and w.ready and w.user_id <> p.user_id and hj.sees(p.user_id, w.user_id, w.scope);
    elsif k = 'person' then select '', q.id into b, t.id from public.people q where q.id = i and q.space_id = p.space_id and not q.kicked;
    else raise exception 'invalid_argument'; end if;
    if not found then raise exception 'gone'; end if;
    select * into t from public.people where id = t.id;
    if t.user_id = p.user_id then raise exception 'not_allowed'; end if;
    if (select count(*) from hj.reports where by_user = p.user_id) >= 30 then raise exception 'slow_down'; end if;
    insert into hj.reports(space_id, kind, item, person_id, by_user, why, more, body)
      values (p.space_id, k, i, t.id, p.user_id, p_data->>'why', left(btrim(coalesce(p_data->>'more', '')), 300), b)
      on conflict (by_user, kind, item) do update set why = excluded.why, more = excluded.more, body = excluded.body, at = now();
    if k = 'work' then select user_id into t.user_id from hj.works where id = i; end if;
    if p_data->>'block' = 'true' and t.user_id is not null then insert into hj.blocks(user_id, target) values (p.user_id, t.user_id) on conflict do nothing; end if;
  elsif p_act in ('block','unblock') then
    select * into t from public.people where id = i and space_id = p.space_id;
    if t.user_id is null then raise exception 'gone'; end if;
    if t.user_id = p.user_id then raise exception 'not_allowed'; end if;
    if p_act = 'block' then insert into hj.blocks(user_id, target) values (p.user_id, t.user_id) on conflict do nothing;
    else delete from hj.blocks where user_id = p.user_id and target = t.user_id; end if;
  elsif p_act = 'list' then
    return coalesce((select jsonb_agg(to_jsonb(x) order by x.at) from (
      select m.id, m.kind, m.why, m.more, m.body, m.at, coalesce(q.name, (select f.name from hj.works w join public.profiles f on f.user_id = w.user_id where m.kind = 'work' and w.id = m.item), '') as name, case when m.space_id <> p.space_id then s.name end as band,
        case m.kind when 'post' then exists (select 1 from public.posts where id = m.item) when 'comment' then exists (select 1 from public.comments where id = m.item) when 'work' then exists (select 1 from hj.works where id = m.item) else false end as live
      from hj.my_reports(p) m join public.spaces s on s.id = m.space_id left join public.people q on q.id = m.person_id order by m.at limit 50) x), '[]'::jsonb);
  elsif p_act in ('del','ok') then
    select * into r from hj.my_reports(p) m where m.id = i;
    if r.id is null then raise exception 'gone'; end if;
    if p_act = 'del' then
      if r.kind = 'post' then delete from public.posts where id = r.item;
      elsif r.kind = 'comment' then delete from public.comments where id = r.item;
      elsif r.kind = 'work' then
        insert into hj.trash(path, user_id) select path, user_id from hj.works where id = r.item and path is not null on conflict do nothing;
        delete from hj.works where id = r.item;
      else raise exception 'invalid_argument'; end if;
    end if;
    delete from hj.reports where kind = r.kind and item = r.item;
  else raise exception 'invalid_argument'; end if;
  return '{}'::jsonb;
end $$;
