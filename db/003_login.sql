-- 로그인: 구글/카카오 계정(auth.users) + 프로필. 숫자 비밀번호는 옛날 자리를 되찾을 때만 쓴다.
create table public.profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 12),
  photo text check (photo is null or (char_length(photo) < 400 and photo ~ '^https://')),
  created_at timestamptz not null default now()
);
alter table public.profiles enable row level security;
revoke all on public.profiles from anon, authenticated;
alter table public.people add column user_id uuid references auth.users(id) on delete set null;
create unique index people_user on public.people(space_id, user_id) where not kicked and user_id is not null;
create index people_user_id on public.people(user_id);

-- 이제 토큰 자리에 팀 id가 온다. 누구인지는 로그인한 계정으로 안다.
create or replace function hj.who(p_token text) returns public.people language plpgsql stable set search_path = '' as $$
declare r public.people; u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  if p_token !~ '^[0-9a-f-]{36}$' then raise exception 'no_access'; end if;
  select * into r from public.people where space_id = p_token::uuid and user_id = u order by kicked, joined_at desc limit 1;
  if r.id is null then raise exception 'no_access'; end if;
  if r.kicked then raise exception 'kicked'; end if;
  return r;
end $$;

create function public.hj_me() returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  return jsonb_build_object('id', u,
    'profile', (select jsonb_build_object('name', name, 'photo', photo) from public.profiles where user_id = u),
    'teams', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'name', s.name, 'role', p.role) order by p.joined_at) from public.people p join public.spaces s on s.id = p.space_id where p.user_id = u and not p.kicked), '[]'::jsonb));
end $$;

create function public.hj_profile(p_name text, p_photo text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare u uuid := auth.uid(); n text := btrim(p_name); ph text := nullif(btrim(p_photo), '');
begin
  if u is null then raise exception 'login'; end if;
  if n is null or char_length(n) not between 1 and 12 or (ph is not null and (ph !~ '^https://[^\s"''<>]+$' or char_length(ph) >= 400)) then return jsonb_build_object('err','bad_input'); end if;
  insert into public.profiles(user_id, name, photo) values (u, n, ph) on conflict (user_id) do update set name = excluded.name, photo = excluded.photo;
  return jsonb_build_object('name', n, 'photo', ph);
end $$;

-- 회원 탈퇴. 팀에 다른 사람이 있는데 팀장이면 먼저 넘겨야 한다.
create function public.hj_bye() returns jsonb language plpgsql security definer set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  if exists (select 1 from public.people p where p.user_id = u and p.role = 'owner' and not p.kicked and exists (select 1 from public.people q where q.space_id = p.space_id and not q.kicked and q.id <> p.id)) then raise exception 'owner_leave'; end if;
  update public.people set kicked = true where user_id = u;
  delete from auth.users where id = u;
  return '{}'::jsonb;
end $$;

drop function public.hj_create(text,text,text);
create function public.hj_create(p_team text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare s public.spaces; u uuid := auth.uid(); n text;
begin
  if u is null then raise exception 'login'; end if;
  select name into n from public.profiles where user_id = u;
  if n is null then raise exception 'no_profile'; end if;
  if p_team is null or char_length(btrim(p_team)) not between 1 and 24 then return jsonb_build_object('err','bad_input'); end if;
  if (select count(*) from public.people where user_id = u and joined_at > now() - interval '1 day') >= 20 then return jsonb_build_object('err','too_many'); end if;
  insert into public.spaces(code, name) values (hj.newcode(), btrim(p_team)) returning * into s;
  insert into public.people(space_id, name, role, user_id) values (s.id, n, 'owner', u);
  return jsonb_build_object('id', s.id);
end $$;

create or replace function public.hj_info(p_code text) returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare s public.spaces;
begin
  select * into s from public.spaces where code = p_code;
  if s.id is null then return jsonb_build_object('err','no_space'); end if;
  return jsonb_build_object('team', s.name,
    'in', case when exists (select 1 from public.people where space_id = s.id and user_id = auth.uid() and not kicked) then s.id end,
    'joined', case when auth.uid() is null then '[]'::jsonb else coalesce((select jsonb_agg(name order by joined_at) from public.people where space_id = s.id and not kicked), '[]'::jsonb) end,
    'names', case when auth.uid() is null then '[]'::jsonb else coalesce((select jsonb_agg(distinct m->>'name') from public.docs d, jsonb_array_elements(case when jsonb_typeof(d.data->'members')='array' then d.data->'members' else '[]'::jsonb end) m where d.space_id = s.id and d.col = 'bands'), '[]'::jsonb) end);
end $$;

drop function public.hj_join(text,text,text);
create function public.hj_join(p_code text, p_name text, p_pin text default null) returns jsonb language plpgsql security definer set search_path = '' as $$
declare s public.spaces; p public.people; n text := btrim(p_name); u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  if not exists (select 1 from public.profiles where user_id = u) then raise exception 'no_profile'; end if;
  select * into s from public.spaces where code = p_code for update;
  if s.id is null then return jsonb_build_object('err','no_space'); end if;
  if n is null or char_length(n) not between 1 and 12 then return jsonb_build_object('err','bad_input'); end if;
  if exists (select 1 from public.people where space_id = s.id and user_id = u and not kicked) then return jsonb_build_object('id', s.id); end if;
  select * into p from public.people where space_id = s.id and name = n and not kicked for update;
  if p.id is null then
    if (select count(*) from public.people where space_id = s.id and not kicked) >= 100 then return jsonb_build_object('err','full'); end if;
    insert into public.people(space_id, name, role, user_id) values (s.id, n,
      case when exists (select 1 from public.people where space_id = s.id and role = 'owner' and not kicked) then 'member' else 'owner' end, u);
  elsif p.user_id is not null or p.pin is null then return jsonb_build_object('err','taken');
  elsif p.locked_until > now() then return jsonb_build_object('err','locked');
  elsif coalesce(p_pin,'') = '' then return jsonb_build_object('err','need_pin');
  elsif extensions.crypt(p_pin, p.pin) <> p.pin then
    update public.people set fails = case when fails >= 4 then 0 else fails + 1 end, locked_until = case when fails >= 4 then now() + interval '10 minutes' end where id = p.id;
    return jsonb_build_object('err','bad_pin');
  else update public.people set user_id = u, pin = null, fails = 0, locked_until = null where id = p.id;
  end if;
  return jsonb_build_object('id', s.id);
end $$;

create or replace function public.hj_load(p_token text) returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); s public.spaces;
begin
  select * into s from public.spaces where id = p.space_id;
  return jsonb_build_object('team', s.name, 'topic', s.id, 'code', case when p.role <> 'member' then s.code end,
    'me', jsonb_build_object('id', p.id, 'name', p.name, 'role', p.role),
    'people', (select jsonb_agg(jsonb_build_object('id', q.id, 'name', q.name, 'role', q.role, 'photo', f.photo) order by q.joined_at) from public.people q left join public.profiles f on f.user_id = q.user_id where q.space_id = s.id and not q.kicked),
    'own', coalesce((select jsonb_agg(col || '/' || id) from public.docs where space_id = s.id and created_by = p.id), '[]'::jsonb),
    'docs', coalesce((select jsonb_object_agg(col, items) from (select col, jsonb_object_agg(id, data) items from public.docs where space_id = s.id group by col) t), '{}'::jsonb));
end $$;

create or replace function public.hj_admin(p_token text, p_act text, p_person uuid default null, p_val text default null) returns void language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); t public.people;
begin
  if p_act = 'leave' then
    if p.role = 'owner' and exists (select 1 from public.people where space_id = p.space_id and not kicked and id <> p.id) then raise exception 'owner_leave'; end if;
    update public.people set kicked = true where id = p.id; return;
  end if;
  if p.role = 'member' then raise exception 'admin_only'; end if;
  if p_act = 'team' then update public.spaces set name = btrim(p_val) where id = p.space_id; return; end if;
  if p_act = 'newcode' then update public.spaces set code = hj.newcode() where id = p.space_id; return; end if;
  select * into t from public.people where id = p_person and space_id = p.space_id and not kicked for update;
  if t.id is null then raise exception 'no_person'; end if;
  if t.id = p.id or t.role = 'owner' or (p.role = 'admin' and t.role = 'admin') then raise exception 'not_allowed'; end if;
  if p_act = 'kick' then
    update public.people set kicked = true where id = t.id;
    update public.spaces set code = hj.newcode() where id = p.space_id;
    update public.docs set data = jsonb_set(data, '{members}', (select coalesce(jsonb_agg(m), '[]'::jsonb) from jsonb_array_elements(data->'members') m where m->>'name' <> t.name)), updated_at = now()
      where space_id = p.space_id and col = 'bands' and jsonb_typeof(data->'members') = 'array';
  elsif p_act = 'role' and p.role = 'owner' and p_val in ('admin','member') then update public.people set role = p_val where id = t.id;
  elsif p_act = 'owner' and p.role = 'owner' then
    update public.people set role = 'admin' where id = p.id; update public.people set role = 'owner' where id = t.id;
  else raise exception 'not_allowed'; end if;
end $$;

drop function hj.session(uuid);
drop table public.sessions;

do $$ declare f text; begin
  foreach f in array array['hj_me()','hj_profile(text,text)','hj_bye()','hj_create(text)','hj_join(text,text,text)'] loop
    execute 'revoke execute on function public.' || f || ' from public, anon'; execute 'grant execute on function public.' || f || ' to authenticated';
  end loop;
  foreach f in array array['hj_load(text)','hj_put(text,text,text,jsonb)','hj_patch(text,text,text,jsonb)','hj_del(text,text,text)','hj_admin(text,text,uuid,text)'] loop
    execute 'revoke execute on function public.' || f || ' from anon';
  end loop; end $$;
