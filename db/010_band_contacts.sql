-- 기존 닉네임 및 개인 정보는 그대로 유지한다. 공유 동의는 밴드 가입 건마다 별도로 저장한다.
alter table public.people add column share_phone boolean not null default false,
                          add column share_instagram boolean not null default false;

create or replace function public.hj_me() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  return jsonb_build_object('id', u,
    'profile', (select jsonb_build_object('name',name,'photo',photo) || details from public.profiles where user_id=u),
    'teams', coalesce((select jsonb_agg(jsonb_build_object(
      'id', s.id, 'name', s.name, 'role', p.role, 'memberId', p.id,
      'sharePhone', p.share_phone, 'shareInstagram', p.share_instagram
    ) order by p.joined_at) from public.people p join public.spaces s on s.id=p.space_id
      where p.user_id=u and not p.kicked), '[]'::jsonb));
end $$;

-- 008의 기존 이름·나이·전화번호 검증을 재사용하고, 저장과 공유 설정을 한 트랜잭션에서 처리한다.
alter function public.hj_save_profile(text,text,jsonb) rename to save_profile_v8;
alter function public.save_profile_v8(text,text,jsonb) set schema hj;
revoke all on function hj.save_profile_v8(text,text,jsonb) from public,anon,authenticated;

create function public.hj_save_profile(p_name text, p_photo text, p_data jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare u uuid := auth.uid(); ig text; result jsonb; prefs jsonb := p_data->'sharing';
begin
  if u is null then raise exception 'login'; end if;
  select details->>'instagram' into ig from public.profiles where user_id=u for update;
  if p_data ? 'instagram' then
    ig := nullif(regexp_replace(btrim(p_data->>'instagram'), '^@', ''), '');
  end if;
  if ig is not null and (ig !~ '^[A-Za-z0-9_.]{1,30}$' or ig ~ '(^[.]|[.]$|[.][.])') then
    return jsonb_build_object('err','bad_instagram');
  end if;
  if prefs is not null and jsonb_typeof(prefs)<>'object' then
    return jsonb_build_object('err','bad_profile');
  end if;
  result := hj.save_profile_v8(p_name,p_photo,p_data);
  if result ? 'err' then return result; end if;
  if ig is not null then
    update public.profiles set details=details || jsonb_build_object('instagram',ig) where user_id=u;
    result := result || jsonb_build_object('instagram',ig);
  end if;
  update public.people p set
    share_phone = (result ? 'phone') and case when prefs ? p.id::text
      then coalesce(prefs->p.id::text->'phone'='true'::jsonb,false) else p.share_phone end,
    share_instagram = (ig is not null) and case when prefs ? p.id::text
      then coalesce(prefs->p.id::text->'instagram'='true'::jsonb,false) else p.share_instagram end
    where p.user_id=u and not p.kicked;
  return result;
end $$;
revoke all on function public.hj_save_profile(text,text,jsonb) from public,anon;
grant execute on function public.hj_save_profile(text,text,jsonb) to authenticated;

-- 연락처는 일반 밴드 동기화 응답(hj_load)에 넣지 않는다.
create function public.hj_contacts(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare actor public.people := hj.who(p_token);
begin
  if actor.role not in ('owner','admin') then raise exception 'admin_only'; end if;
  return coalesce((select jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
    'name',p.name, 'part',p.part,
    'phone', case when p.share_phone then f.details->>'phone' end,
    'instagram', case when p.share_instagram then f.details->>'instagram' end
  )) order by p.joined_at)
  from public.people p join public.profiles f on f.user_id=p.user_id
  where p.space_id=actor.space_id and not p.kicked), '[]'::jsonb);
end $$;
revoke all on function public.hj_contacts(text) from public,anon;
grant execute on function public.hj_contacts(text) to authenticated;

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
