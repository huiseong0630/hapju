-- 최근 활동 시간. 같은 밴드 사람끼리만, 끈 사람은 남의 것도 못 본다. 시각 대신 '몇 초 전'만 내보낸다.
create table public.activity(
  user_id uuid primary key references auth.users(id) on delete cascade,
  at timestamptz,
  off boolean not null default false,
  check (not off or at is null));
alter table public.activity enable row level security;
revoke all on public.activity from public, anon, authenticated;

create function public.hj_here(p_token text, p_off boolean default null) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); o boolean;
begin
  insert into public.activity as a(user_id, at, off)
    values (p.user_id, case when coalesce(p_off, false) then null else now() end, coalesce(p_off, false))
    on conflict (user_id) do update set off = coalesce(p_off, a.off), at = case when coalesce(p_off, a.off) then null else now() end
    returning off into o;
  if o then return jsonb_build_object('off', true, 'ago', '{}'::jsonb); end if;
  return jsonb_build_object('off', false, 'ago', coalesce((
    select jsonb_object_agg(q.id, greatest(0, extract(epoch from now() - a.at)::bigint))
    from public.people q join public.activity a on a.user_id = q.user_id
    where q.space_id = p.space_id and not q.kicked and a.at > now() - interval '30 days'), '{}'::jsonb));
end $$;
revoke all on function public.hj_here(text, boolean) from public, anon;
grant execute on function public.hj_here(text, boolean) to authenticated;
