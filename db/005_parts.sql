-- 밴드 안에서 내 파트. 본인이나 관리자가 바꾼다
alter table public.people add column if not exists part text check (part is null or char_length(part) <= 10);

create or replace function public.hj_part(p_token text, p_person uuid, p_val text) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); t uuid := coalesce(p_person, p.id);
begin
  if t <> p.id and p.role = 'member' then raise exception 'not_yours'; end if;
  if char_length(p_val) > 10 then raise exception 'invalid_argument'; end if;
  update public.people set part = nullif(btrim(p_val), '') where id = t and space_id = p.space_id and not kicked;
end $$;
revoke all on function public.hj_part(text, uuid, text) from public, anon;
grant execute on function public.hj_part(text, uuid, text) to authenticated;

create or replace function public.hj_load(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); s public.spaces;
begin
  select * into s from public.spaces where id = p.space_id;
  return jsonb_build_object('team', s.name, 'topic', s.id, 'code', case when p.role <> 'member' then s.code end,
    'me', jsonb_build_object('id', p.id, 'name', p.name, 'role', p.role),
    'people', (select jsonb_agg(jsonb_build_object('id', q.id, 'name', q.name, 'role', q.role, 'part', q.part, 'photo', f.photo) order by q.joined_at) from public.people q left join public.profiles f on f.user_id = q.user_id where q.space_id = s.id and not q.kicked),
    'own', coalesce((select jsonb_agg(col || '/' || id) from public.docs where space_id = s.id and created_by = p.id), '[]'::jsonb),
    'docs', coalesce((select jsonb_object_agg(col, items) from (select col, jsonb_object_agg(id, data) items from public.docs where space_id = s.id group by col) t), '{}'::jsonb));
end $$;
