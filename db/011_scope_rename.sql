-- 상세 정보 공개 범위를 본인이 항목마다 고른다. profiles.scope = {info, phone, instagram: 'band'|'all'}, 없으면 나만 본다.
-- 010의 밴드별 켜기(people.share, hj_share)는 이걸로 바뀌어서 안 쓴다.
alter table public.profiles add column scope jsonb not null default '{}'::jsonb;

-- p_all이면 '모두'로 연 것만, 아니면 '내 밴드'와 '모두'로 연 것
create function hj.shown(d jsonb, s jsonb, p_all boolean) returns jsonb language sql immutable set search_path = '' as $$
  select coalesce(jsonb_object_agg(k, v), '{}'::jsonb) from jsonb_each(coalesce(d, '{}'::jsonb)) t(k, v)
  where s->>(case when k in ('fullName','school','age','gender') then 'info' when k in ('phone','instagram') then k end) = any (case when p_all then array['all'] else array['band','all'] end) $$;
revoke all on function hj.shown(jsonb,jsonb,boolean) from public, anon, authenticated;

create or replace function public.hj_me() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  return jsonb_build_object('id', u,
    'profile', (select jsonb_build_object('name', name, 'photo', photo, 'scope', scope) || details from public.profiles where user_id = u),
    'teams', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'name', s.name, 'role', p.role) order by p.joined_at)
                       from public.people p join public.spaces s on s.id = p.space_id
                       where p.user_id = u and not p.kicked), '[]'::jsonb));
end $$;

-- 008의 이름·나이·전화번호 검증을 그대로 쓰고 인스타그램과 공개 범위를 한 번에 저장한다.
alter function public.hj_save_profile(text,text,jsonb) rename to save_profile_v8;
alter function public.save_profile_v8(text,text,jsonb) set schema hj;
revoke all on function hj.save_profile_v8(text,text,jsonb) from public, anon, authenticated;

create function public.hj_save_profile(p_name text, p_photo text, p_data jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare u uuid := auth.uid(); ig text; r jsonb; sc jsonb;
begin
  if u is null then raise exception 'login'; end if;
  select details->>'instagram' into ig from public.profiles where user_id = u for update;
  if p_data ? 'instagram' then ig := nullif(regexp_replace(btrim(p_data->>'instagram'), '^@', ''), ''); end if;
  if ig is not null and (ig !~ '^[A-Za-z0-9_.]{1,30}$' or ig ~ '(^[.]|[.]$|[.][.])') then return jsonb_build_object('err', 'bad_instagram'); end if;
  r := hj.save_profile_v8(p_name, p_photo, p_data);
  if r ? 'err' then return r; end if;
  update public.profiles set
    details = details || case when ig is null then '{}'::jsonb else jsonb_build_object('instagram', ig) end,
    scope = case when jsonb_typeof(p_data->'scope') = 'object' then
      (select coalesce(jsonb_object_agg(k, v), '{}'::jsonb) from jsonb_each_text(p_data->'scope') t(k, v) where k in ('info','phone','instagram') and v in ('band','all'))
      else scope end
    where user_id = u returning scope into sc;
  return r || jsonb_build_object('scope', sc) || case when ig is null then '{}'::jsonb else jsonb_build_object('instagram', ig) end;
end $$;
revoke all on function public.hj_save_profile(text,text,jsonb) from public, anon;
grant execute on function public.hj_save_profile(text,text,jsonb) to authenticated;

-- 다른 밴드 사람 찾기: 닉네임(또는 공개한 이름)이 정확히 같고, 본인이 '모두'로 연 것만 나온다. 목록은 못 뽑는다.
create function public.hj_find(p_name text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare q text := btrim(p_name);
begin
  if auth.uid() is null then raise exception 'login'; end if;
  if q is null or char_length(q) not between 1 and 40 then return '[]'::jsonb; end if;
  return coalesce((select jsonb_agg(jsonb_build_object('name', x.name, 'info', x.i) order by x.name) from (
    select f.name, hj.shown(f.details, f.scope, true) as i from public.profiles f
    where f.name = q or (f.scope->>'info' = 'all' and f.details->>'fullName' = q) limit 50) x where x.i <> '{}'::jsonb), '[]'::jsonb);
end $$;
revoke all on function public.hj_find(text) from public, anon;
grant execute on function public.hj_find(text) to authenticated;

-- 밴드 사람들한테는 '내 밴드'나 '모두'로 연 항목만 나간다
create or replace function public.hj_load(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); s public.spaces;
begin
  select * into s from public.spaces where id = p.space_id;
  return jsonb_build_object('team', s.name, 'topic', s.id, 'code', case when p.role <> 'member' then s.code end,
    'me', jsonb_build_object('id', p.id, 'name', p.name, 'role', p.role),
    'people', (select jsonb_agg(jsonb_build_object('id', q.id, 'name', q.name, 'role', q.role, 'part', q.part, 'photo', f.photo)
      || case when f.user_id is not null then jsonb_build_object('info', hj.shown(f.details, f.scope, false)) else '{}'::jsonb end order by q.joined_at)
      from public.people q left join public.profiles f on f.user_id = q.user_id where q.space_id = s.id and not q.kicked),
    'board', greatest((select max(created_at) from public.posts where space_id = s.id and person_id is distinct from p.id), (select max(created_at) from public.comments where space_id = s.id and person_id is distinct from p.id)),
    'own', coalesce((select jsonb_agg(col || '/' || id) from public.docs where space_id = s.id and created_by = p.id), '[]'::jsonb),
    'docs', coalesce((select jsonb_object_agg(col, items) from (select col, jsonb_object_agg(id, data) items from public.docs where space_id = s.id group by col) t), '{}'::jsonb));
end $$;

drop function public.hj_share(text,text);

-- 계정이나 다른 밴드에 영향을 주지 않고 007의 팀 명단·시간표·담당자 연결을 옮긴다.
create function public.hj_rename_member(p_token text, p_person uuid, p_val text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare actor public.people := hj.who(p_token); p public.people; n text := btrim(p_val);
begin
  perform 1 from public.spaces where id=actor.space_id for update;
  select * into actor from public.people where id=actor.id and not kicked for update;
  if actor.id is null then raise exception 'no_access'; end if;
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
revoke all on function public.hj_rename_member(text,uuid,text) from public,anon;
grant execute on function public.hj_rename_member(text,uuid,text) to authenticated;

create or replace function public.hj_rename(p_token text, p_val text) returns jsonb
language sql security definer set search_path = '' as $$
  select public.hj_rename_member(p_token,null,p_val)
$$;
