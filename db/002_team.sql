-- 팀 계정: 이름+숫자 비밀번호 입장, 팀장/공동관리자/멤버, 내보내기, 공지
alter table public.spaces add column name text not null default '우리 팀' check (char_length(name) between 1 and 24);
alter table public.docs drop constraint docs_col_check;
alter table public.docs add constraint docs_col_check check (col in ('bands','events','songs','gigs','polls','notices'));

create table public.people (
  id uuid primary key default gen_random_uuid(),
  space_id uuid not null references public.spaces(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 12),
  role text not null default 'member' check (role in ('owner','admin','member')),
  pin text,
  fails int not null default 0,
  locked_until timestamptz,
  kicked boolean not null default false,
  joined_at timestamptz not null default now()
);
create unique index people_name on public.people(space_id, name) where not kicked;
create unique index people_owner on public.people(space_id) where role = 'owner' and not kicked;
create table public.sessions (
  hash text primary key,
  person_id uuid not null references public.people(id) on delete cascade,
  created_at timestamptz not null default now()
);
create index sessions_person on public.sessions(person_id);
alter table public.docs add column created_by uuid references public.people(id) on delete set null;
create index docs_created_by on public.docs(created_by);
alter table public.people enable row level security;
alter table public.sessions enable row level security;
revoke all on public.people, public.sessions from anon, authenticated;

drop function public.hj_create();
drop function public.hj_load(text);
drop function public.hj_put(text,text,text,jsonb);
drop function public.hj_patch(text,text,text,jsonb);
drop function public.hj_del(text,text,text);
drop function hj.sid(text);

create function hj.hash(t text) returns text language sql immutable set search_path = '' as $$ select encode(extensions.digest(t, 'sha256'), 'hex') $$;
create function hj.newcode() returns text language sql volatile set search_path = '' as $$ select encode(extensions.gen_random_bytes(12), 'hex') $$;
create function hj.session(p uuid) returns text language plpgsql set search_path = '' as $$
declare t text := encode(extensions.gen_random_bytes(24), 'hex');
begin insert into public.sessions(hash, person_id) values (hj.hash(t), p); return t; end $$;
create function hj.who(p_token text) returns public.people language plpgsql stable set search_path = '' as $$
declare r public.people;
begin
  select p.* into r from public.sessions s join public.people p on p.id = s.person_id where s.hash = hj.hash(p_token);
  if r.id is null then raise exception 'no_access'; end if;
  if r.kicked then raise exception 'kicked'; end if;
  return r;
end $$;
-- 본인 것으로 치는 키: 본인 id, 이름, 밴드 안에서 이름이 같은 멤버 id
create function hj.mine(p public.people) returns text[] language sql stable set search_path = '' as $$
  select array[p.id::text, p.name] || coalesce((select array_agg(m->>'id') from public.docs d, jsonb_array_elements(case when jsonb_typeof(d.data->'members')='array' then d.data->'members' else '[]'::jsonb end) m
    where d.space_id = p.space_id and d.col = 'bands' and m->>'name' = p.name), '{}') $$;
create function hj.field(c text) returns text language sql immutable set search_path = '' as $$ select case c when 'events' then 'att' when 'songs' then 'ready' when 'polls' then 'votes' when 'notices' then 'read' end $$;

create function public.hj_create(p_team text, p_name text, p_pin text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare s public.spaces; pid uuid;
begin
  if p_pin !~ '^[0-9]{4,6}$' or char_length(btrim(p_name)) not between 1 and 12 or char_length(btrim(p_team)) not between 1 and 24 then return jsonb_build_object('err','bad_input'); end if;
  if (select count(*) from public.spaces where created_at > now() - interval '1 hour') >= 60 then return jsonb_build_object('err','too_many'); end if;
  insert into public.spaces(code, name) values (hj.newcode(), btrim(p_team)) returning * into s;
  insert into public.people(space_id, name, role, pin) values (s.id, btrim(p_name), 'owner', extensions.crypt(p_pin, extensions.gen_salt('bf', 8))) returning id into pid;
  return jsonb_build_object('token', hj.session(pid), 'code', s.code);
end $$;

create function public.hj_info(p_code text) returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare s public.spaces;
begin
  select * into s from public.spaces where code = p_code;
  if s.id is null then return jsonb_build_object('err','no_space'); end if;
  return jsonb_build_object('team', s.name,
    'joined', coalesce((select jsonb_agg(name order by joined_at) from public.people where space_id = s.id and not kicked), '[]'::jsonb),
    'names', coalesce((select jsonb_agg(distinct m->>'name') from public.docs d, jsonb_array_elements(case when jsonb_typeof(d.data->'members')='array' then d.data->'members' else '[]'::jsonb end) m where d.space_id = s.id and d.col = 'bands'), '[]'::jsonb));
end $$;

create function public.hj_join(p_code text, p_name text, p_pin text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare s public.spaces; p public.people; n text := btrim(p_name);
begin
  select * into s from public.spaces where code = p_code for update;
  if s.id is null then return jsonb_build_object('err','no_space'); end if;
  if p_pin !~ '^[0-9]{4,6}$' or char_length(n) not between 1 and 12 then return jsonb_build_object('err','bad_input'); end if;
  select * into p from public.people where space_id = s.id and name = n and not kicked for update;
  if p.id is null then
    if (select count(*) from public.people where space_id = s.id and not kicked) >= 100 then return jsonb_build_object('err','full'); end if;
    insert into public.people(space_id, name, role, pin) values (s.id, n,
      case when exists (select 1 from public.people where space_id = s.id and role = 'owner' and not kicked) then 'member' else 'owner' end,
      extensions.crypt(p_pin, extensions.gen_salt('bf', 8))) returning * into p;
  elsif p.pin is null then
    update public.people set pin = extensions.crypt(p_pin, extensions.gen_salt('bf', 8)), fails = 0, locked_until = null where id = p.id;
  elsif p.locked_until > now() then return jsonb_build_object('err','locked');
  elsif extensions.crypt(p_pin, p.pin) <> p.pin then
    update public.people set fails = case when fails >= 4 then 0 else fails + 1 end, locked_until = case when fails >= 4 then now() + interval '10 minutes' end where id = p.id;
    return jsonb_build_object('err','bad_pin');
  else update public.people set fails = 0, locked_until = null where id = p.id;
  end if;
  return jsonb_build_object('token', hj.session(p.id), 'code', s.code);
end $$;

create function public.hj_load(p_token text) returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); s public.spaces;
begin
  select * into s from public.spaces where id = p.space_id;
  return jsonb_build_object('team', s.name, 'topic', s.id, 'code', case when p.role <> 'member' then s.code end,
    'me', jsonb_build_object('id', p.id, 'name', p.name, 'role', p.role),
    'people', (select jsonb_agg(jsonb_build_object('id', id, 'name', name, 'role', role) order by joined_at) from public.people where space_id = s.id and not kicked),
    'own', coalesce((select jsonb_agg(col || '/' || id) from public.docs where space_id = s.id and created_by = p.id), '[]'::jsonb),
    'docs', coalesce((select jsonb_object_agg(col, items) from (select col, jsonb_object_agg(id, data) items from public.docs where space_id = s.id group by col) t), '{}'::jsonb));
end $$;

create function public.hj_put(p_token text, p_col text, p_id text, p_data jsonb) returns void language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); old jsonb; f text := hj.field(p_col); d jsonb := p_data;
begin
  if p.role = 'member' and p_col in ('bands','notices') then raise exception 'admin_only'; end if;
  select data into old from public.docs where space_id = p.space_id and col = p_col and id = p_id for update;
  if old is null then
    if (select count(*) from public.docs where space_id = p.space_id) >= 3000 then raise exception 'space_full'; end if;
  elsif p.role = 'member' and f is not null then
    d := d - f; if old ? f then d := d || jsonb_build_object(f, old -> f); end if;
  end if;
  insert into public.docs(space_id, col, id, data, created_by) values (p.space_id, p_col, p_id, d, p.id)
  on conflict (space_id, col, id) do update set data = excluded.data, updated_at = now();
end $$;

create function public.hj_patch(p_token text, p_col text, p_id text, p_data jsonb) returns void language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); f text := hj.field(p_col);
begin
  if p.role = 'member' then
    if p_col = 'bands' then raise exception 'admin_only'; end if;
    if p_col = 'notices' and exists (select 1 from jsonb_object_keys(p_data) k where k <> 'read') then raise exception 'admin_only'; end if;
    if f is not null and p_data ? f and (jsonb_typeof(p_data -> f) <> 'object' or exists (select 1 from jsonb_object_keys(p_data -> f) k where k <> all (hj.mine(p)))) then raise exception 'not_yours'; end if;
  end if;
  update public.docs set data = hj.merge(data, p_data), updated_at = now() where space_id = p.space_id and col = p_col and id = p_id;
end $$;

create function public.hj_del(p_token text, p_col text, p_id text) returns void language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token);
begin
  if p.role = 'member' and (p_col in ('bands','notices') or exists (select 1 from public.docs where space_id = p.space_id and col = p_col and id = p_id and created_by is distinct from p.id)) then raise exception 'admin_only'; end if;
  delete from public.docs where space_id = p.space_id and col = p_col and id = p_id;
end $$;

create function public.hj_admin(p_token text, p_act text, p_person uuid default null, p_val text default null) returns void language plpgsql security definer set search_path = '' as $$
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
  elsif p_act = 'pin' then
    update public.people set pin = null, fails = 0, locked_until = null where id = t.id; delete from public.sessions where person_id = t.id;
  elsif p_act = 'role' and p.role = 'owner' and p_val in ('admin','member') then update public.people set role = p_val where id = t.id;
  elsif p_act = 'owner' and p.role = 'owner' then
    update public.people set role = 'admin' where id = p.id; update public.people set role = 'owner' where id = t.id;
  else raise exception 'not_allowed'; end if;
end $$;

do $$ declare f text; begin
  foreach f in array array['hj_create(text,text,text)','hj_info(text)','hj_join(text,text,text)','hj_load(text)','hj_put(text,text,text,jsonb)','hj_patch(text,text,text,jsonb)','hj_del(text,text,text)','hj_admin(text,text,uuid,text)'] loop
    execute 'revoke execute on function public.' || f || ' from public'; execute 'grant execute on function public.' || f || ' to anon, authenticated';
  end loop; end $$;
