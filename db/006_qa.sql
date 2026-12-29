-- 나가거나 탈퇴하면 명단에서도 빼기, 탈퇴할 수 있는지 먼저 물어보기, 셋리스트·챙길 것을 하나씩 바꾸기
create or replace function hj.drop_name(s uuid, n text) returns void language sql set search_path = '' as $$
  update public.docs set data = jsonb_set(data, '{members}', (select coalesce(jsonb_agg(m), '[]'::jsonb) from jsonb_array_elements(data->'members') m where m->>'name' <> n)), updated_at = now()
  where space_id = s and col = 'bands' and jsonb_typeof(data->'members') = 'array' $$;
revoke all on function hj.drop_name(uuid, text) from public;

create or replace function public.hj_admin(p_token text, p_act text, p_person uuid default null, p_val text default null) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); t public.people;
begin
  if p_act = 'leave' then
    if p.role = 'owner' and exists (select 1 from public.people where space_id = p.space_id and not kicked and id <> p.id) then raise exception 'owner_leave'; end if;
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
  elsif p_act = 'owner' and p.role = 'owner' then
    update public.people set role = 'admin' where id = p.id; update public.people set role = 'owner' where id = t.id;
  else raise exception 'not_allowed'; end if;
end $$;

-- 리더라서 탈퇴를 못 하게 막는 밴드 이름들
create or replace function public.hj_bye_check() returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  return coalesce((select jsonb_agg(s.name order by s.name) from public.people p join public.spaces s on s.id = p.space_id
    where p.user_id = u and p.role = 'owner' and not p.kicked and exists (select 1 from public.people q where q.space_id = p.space_id and not q.kicked and q.id <> p.id)), '[]'::jsonb);
end $$;
revoke all on function public.hj_bye_check() from public, anon;
grant execute on function public.hj_bye_check() to authenticated;

create or replace function public.hj_bye() returns jsonb language plpgsql security definer set search_path = '' as $$
declare u uuid := auth.uid(); r record;
begin
  if u is null then raise exception 'login'; end if;
  if jsonb_array_length(public.hj_bye_check()) > 0 then raise exception 'owner_leave'; end if;
  for r in select space_id, name from public.people where user_id = u and not kicked loop perform hj.drop_name(r.space_id, r.name); end loop;
  update public.people set kicked = true where user_id = u;
  delete from auth.users where id = u;
  return '{}'::jsonb;
end $$;

-- 여럿이 동시에 셋리스트를 만져도 서로 안 지우게 id로 하나씩
create or replace function public.hj_item(p_token text, p_col text, p_id text, p_val text, p_data jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); l jsonb; f text := split_part(p_val, ':', 1); op text := split_part(p_val, ':', 2);
begin
  if p_col <> 'gigs' or f not in ('items','todo') then raise exception 'invalid_argument'; end if;
  select data -> f into l from public.docs where space_id = p.space_id and col = p_col and id = p_id for update;
  if not found then return; end if;
  if jsonb_typeof(l) is distinct from 'array' then l := '[]'::jsonb; end if;
  if op = 'add' then l := l || p_data;
  elsif op = 'del' then l := (select coalesce(jsonb_agg(x order by n), '[]'::jsonb) from jsonb_array_elements(l) with ordinality t(x, n) where x->>'id' is distinct from p_data->>'id');
  elsif op = 'set' then l := (select coalesce(jsonb_agg(case when x->>'id' = p_data->>'id' then x || p_data else x end order by n), '[]'::jsonb) from jsonb_array_elements(l) with ordinality t(x, n));
  elsif op = 'sort' then l := (select coalesce(jsonb_agg(x order by coalesce(o.k, 100000), n), '[]'::jsonb) from jsonb_array_elements(l) with ordinality t(x, n) left join jsonb_array_elements_text(p_data) with ordinality o(i, k) on o.i = x->>'id');
  else raise exception 'invalid_argument'; end if;
  update public.docs set data = jsonb_set(data, array[f], l, true), updated_at = now() where space_id = p.space_id and col = p_col and id = p_id;
end $$;
revoke all on function public.hj_item(text, text, text, text, jsonb) from public, anon;
grant execute on function public.hj_item(text, text, text, text, jsonb) to authenticated;
