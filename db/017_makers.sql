-- 앱 만든 사람은 기능 테스트를 하느라 리더 기능을 쓴다. 역할은 멤버 그대로다.
-- 만든 사람이 리더인 밴드에서만 된다. 남이 리더인 밴드에서는 그냥 멤버다. 리더 양도는 진짜 리더만 한다.
-- 명단(hj.makers)은 서버에서만 넣고 뺀다. 여기에는 적지 않는다.
create table if not exists hj.makers (user_id uuid primary key references auth.users(id) on delete cascade);
alter table hj.makers enable row level security;
revoke all on hj.makers from public, anon, authenticated;

-- 진짜 리더가 아닌데 리더 기능을 쓰는 사람인지
create or replace function hj.maker(p public.people) returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from hj.makers where user_id = p.user_id)
    and not exists (select 1 from public.people where id = p.id and role = 'owner')
    and exists (select 1 from public.people o join hj.makers m on m.user_id = o.user_id where o.space_id = p.space_id and o.role = 'owner' and not o.kicked) $$;
revoke all on function hj.maker(public.people) from public, anon, authenticated;

create or replace function hj.who(p_token text) returns public.people language plpgsql stable set search_path = '' as $$
declare r public.people; u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  if p_token !~ '^[0-9a-f-]{36}$' then raise exception 'no_access'; end if;
  select * into r from public.people where space_id = p_token::uuid and user_id = u order by kicked, joined_at desc limit 1;
  if r.id is null then raise exception 'no_access'; end if;
  if r.kicked then raise exception 'kicked'; end if;
  if hj.maker(r) then r.role := 'owner'; end if;
  return r;
end $$;

create or replace function public.hj_me() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  return jsonb_build_object('id', u,
    'profile', (select jsonb_build_object('name', name, 'photo', photo, 'scope', scope) || details from public.profiles where user_id = u),
    'teams', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'name', s.name, 'role', case when hj.maker(p) then 'owner' else p.role end) order by p.joined_at)
                       from public.people p join public.spaces s on s.id = p.space_id
                       where p.user_id = u and not p.kicked), '[]'::jsonb));
end $$;

create or replace function public.hj_load(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); s public.spaces;
begin
  select * into s from public.spaces where id = p.space_id;
  return jsonb_build_object('team', s.name, 'topic', s.id, 'code', case when p.role <> 'member' then s.code end,
    'me', jsonb_build_object('id', p.id, 'name', p.name, 'role', p.role, 'maker', hj.maker(p)),
    'people', (select jsonb_agg(jsonb_build_object('id', q.id, 'name', q.name, 'role', q.role, 'maker', hj.maker(q), 'part', q.part, 'photo', f.photo)
      || case when f.user_id is not null then jsonb_build_object('info', hj.shown(f.details, f.scope, false)) else '{}'::jsonb end order by q.joined_at)
      from public.people q left join public.profiles f on f.user_id = q.user_id where q.space_id = s.id and not q.kicked),
    'board', greatest((select max(created_at) from public.posts where space_id = s.id and person_id is distinct from p.id), (select max(created_at) from public.comments where space_id = s.id and person_id is distinct from p.id)),
    'own', coalesce((select jsonb_agg(col || '/' || id) from public.docs where space_id = s.id and created_by = p.id), '[]'::jsonb),
    'docs', coalesce((select jsonb_object_agg(col, items) from (select col, jsonb_object_agg(id, data) items from public.docs where space_id = s.id group by col) t), '{}'::jsonb))
    || hj.gig_host(s.id) || jsonb_build_object('visits', hj.gig_visits(s.id));
end $$;

create or replace function public.hj_admin(p_token text, p_act text, p_person uuid default null, p_val text default null) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); t public.people;
begin
  if p_act = 'leave' then
    if p.role = 'owner' and not hj.maker(p) and exists (select 1 from public.people where space_id = p.space_id and not kicked and id <> p.id) then raise exception 'owner_leave'; end if;
    update public.people set kicked = true where id = p.id; perform hj.drop_name(p.space_id, p.name); return;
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
    perform hj.drop_name(p.space_id, t.name);
  elsif p_act = 'role' and p.role = 'owner' and p_val in ('admin','member') then update public.people set role = p_val where id = t.id;
  elsif p_act = 'owner' and p.role = 'owner' and not hj.maker(p) then
    update public.people set role = 'admin' where id = p.id; update public.people set role = 'owner' where id = t.id;
  else raise exception 'not_allowed'; end if;
end $$;

create or replace function public.hj_rename_member(p_token text, p_person uuid, p_val text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare actor public.people := hj.who(p_token); p public.people; n text := btrim(p_val);
begin
  perform 1 from public.spaces where id=actor.space_id for update;
  select * into actor from public.people where id=actor.id and not kicked for update;
  if actor.id is null then raise exception 'no_access'; end if;
  if hj.maker(actor) then actor.role := 'owner'; end if;
  select * into p from public.people where space_id=actor.space_id and id=coalesce(p_person,actor.id) and not kicked for update;
  if p.id is null then raise exception 'no_person'; end if;
  if p.id<>actor.id and not (actor.role='owner' or (actor.role='admin' and p.role='member')) then
    raise exception 'not_allowed';
  end if;
  if n is null or char_length(n) not between 1 and 12 then return jsonb_build_object('err','bad_input'); end if;
  if n = p.name then return '{}'::jsonb; end if;
  if exists (select 1 from public.people where space_id = p.space_id and not kicked and name = n)
    or exists (select 1 from public.docs d, jsonb_array_elements(case when jsonb_typeof(d.data->'members') = 'array' then d.data->'members' else '[]'::jsonb end) m where d.space_id = p.space_id and d.col = 'bands' and m->>'name' = n)
    then return jsonb_build_object('err','taken'); end if;
  update public.people set name = n where id = p.id;
  update public.docs set data = jsonb_set(data, '{members}', (select coalesce(jsonb_agg(case when m->>'name' = p.name then m || jsonb_build_object('name', n) else m end order by o), '[]'::jsonb) from jsonb_array_elements(data->'members') with ordinality t(m, o))), updated_at = now()
    where space_id = p.space_id and col = 'bands' and jsonb_typeof(data->'members') = 'array';
  update public.docs set data = jsonb_set(data, '{votes}', ((data->'votes') - p.name) || jsonb_build_object(n, data->'votes'->p.name)), updated_at = now()
    where space_id = p.space_id and col = 'polls' and jsonb_typeof(data->'votes') = 'object' and data->'votes' ? p.name;
  update public.docs set data = jsonb_set(data, '{todo}', (select coalesce(jsonb_agg(case when m->>'who' = p.name then m || jsonb_build_object('who', n) else m end order by o), '[]'::jsonb) from jsonb_array_elements(data->'todo') with ordinality t(m, o))), updated_at = now()
    where space_id = p.space_id and col = 'gigs' and jsonb_typeof(data->'todo') = 'array';
  return '{}'::jsonb;
end $$;
