-- 남이 만든 것 고치기 막는 옵션(bands/all 문서의 lock), 밴드에서 쓰는 이름 바꾸기
create or replace function hj.locked(p public.people, c text, i text) returns boolean language sql stable set search_path = '' as $$
  select p.role = 'member' and c in ('events','songs','gigs')
    and exists (select 1 from public.docs where space_id = p.space_id and col = 'bands' and id = 'all' and data->'lock' = 'true'::jsonb)
    and exists (select 1 from public.docs where space_id = p.space_id and col = c and id = i and created_by is distinct from p.id) $$;
revoke all on function hj.locked(public.people, text, text) from public;

create or replace function public.hj_put(p_token text, p_col text, p_id text, p_data jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); old jsonb; f text := hj.field(p_col); d jsonb := p_data;
begin
  if p.role = 'member' and p_col in ('bands','notices') then raise exception 'admin_only'; end if;
  if hj.locked(p, p_col, p_id) then raise exception 'locked'; end if;
  select data into old from public.docs where space_id = p.space_id and col = p_col and id = p_id for update;
  if old is null then
    if (select count(*) from public.docs where space_id = p.space_id) >= 3000 then raise exception 'space_full'; end if;
  elsif p.role = 'member' and f is not null then
    d := d - f; if old ? f then d := d || jsonb_build_object(f, old -> f); end if;
  end if;
  insert into public.docs(space_id, col, id, data, created_by) values (p.space_id, p_col, p_id, d, p.id)
  on conflict (space_id, col, id) do update set data = excluded.data, updated_at = now();
end $$;

create or replace function public.hj_patch(p_token text, p_col text, p_id text, p_data jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); f text := hj.field(p_col);
begin
  if p.role = 'member' then
    if p_col = 'bands' then raise exception 'admin_only'; end if;
    if p_col = 'notices' and exists (select 1 from jsonb_object_keys(p_data) k where k <> 'read') then raise exception 'admin_only'; end if;
    if exists (select 1 from jsonb_object_keys(p_data) k where k is distinct from f and k <> 'todo') and hj.locked(p, p_col, p_id) then raise exception 'locked'; end if;
    if f is not null and p_data ? f and (jsonb_typeof(p_data -> f) <> 'object' or exists (select 1 from jsonb_object_keys(p_data -> f) k where k <> all (hj.mine(p)))) then raise exception 'not_yours'; end if;
  end if;
  update public.docs set data = hj.merge(data, p_data), updated_at = now() where space_id = p.space_id and col = p_col and id = p_id;
end $$;

create or replace function public.hj_item(p_token text, p_col text, p_id text, p_val text, p_data jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); l jsonb; f text := split_part(p_val, ':', 1); op text := split_part(p_val, ':', 2);
begin
  if p_col <> 'gigs' or f not in ('items','todo') then raise exception 'invalid_argument'; end if;
  if f = 'items' and hj.locked(p, p_col, p_id) then raise exception 'locked'; end if;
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

-- 이름은 명단, 시간표 답, 챙길 것 담당에도 적혀 있어서 같이 바꾼다
create or replace function public.hj_rename(p_token text, p_val text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); n text := btrim(p_val);
begin
  if n is null or char_length(n) not between 1 and 12 then return jsonb_build_object('err','bad_input'); end if;
  if n = p.name then return '{}'::jsonb; end if;
  perform 1 from public.spaces where id = p.space_id for update;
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
revoke all on function public.hj_rename(text, text) from public, anon;
grant execute on function public.hj_rename(text, text) to authenticated;
