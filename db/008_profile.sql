-- profiles.name은 밴드에서 쓸 기본 닉네임이다. 개인 정보는 hj_load나 hj_info에 넣지 않는다.
alter table public.profiles add column details jsonb not null default '{}'::jsonb;

create or replace function public.hj_me() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'login'; end if;
  return jsonb_build_object('id', u,
    'profile', (select jsonb_build_object('name', name, 'photo', photo) || details
                from public.profiles where user_id = u),
    'teams', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'name', s.name, 'role', p.role) order by p.joined_at)
                       from public.people p join public.spaces s on s.id = p.space_id
                       where p.user_id = u and not p.kicked), '[]'::jsonb));
end $$;

-- 예전 앱의 hj_profile(text,text) 호출은 개인 정보에 영향을 주지 않는다.
create function public.hj_save_profile(p_name text, p_photo text, p_data jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  u uuid := auth.uid();
  full_name text := nullif(btrim(p_data->>'fullName'), '');
  age text := nullif(btrim(p_data->>'age'), '');
  school text := nullif(btrim(p_data->>'school'), '');
  gender text := nullif(btrim(p_data->>'gender'), '');
  phone text := nullif(btrim(p_data->>'phone'), '');
  part text := nullif(btrim(p_data->>'part'), '');
  result jsonb;
  fields jsonb;
begin
  if u is null then raise exception 'login'; end if;
  if jsonb_typeof(p_data) is distinct from 'object'
    or char_length(full_name) > 40 or char_length(school) > 60
    or gender not in ('여성','남성','기타')
    or part not in ('보컬','일렉기타','통기타','베이스','건반','드럼','기타 악기')
    then return jsonb_build_object('err','bad_profile'); end if;
  if age !~ '^([1][4-9]|[2-9][0-9]|1[01][0-9]|120)$'
    then return jsonb_build_object('err','bad_age'); end if;
  if char_length(phone) > 24 or phone !~ '^[+]?[0-9][0-9 -]*[0-9]$'
    or char_length(regexp_replace(phone, '[^0-9]', '', 'g')) not between 8 and 15
    then return jsonb_build_object('err','bad_phone'); end if;
  fields := jsonb_strip_nulls(jsonb_build_object(
    'fullName',full_name, 'age',age::int, 'school',school,
    'gender',gender, 'phone',phone, 'part',part));
  result := public.hj_profile(p_name,p_photo);
  if result ? 'err' then return result; end if;
  update public.profiles set details = fields where user_id = u;
  return result || fields;
end $$;
revoke all on function public.hj_save_profile(text,text,jsonb) from public, anon;
grant execute on function public.hj_save_profile(text,text,jsonb) to authenticated;
