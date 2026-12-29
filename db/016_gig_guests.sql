-- 공연에 다른 밴드 초대: 초대받은 밴드 사람도 공연과 셋리스트를 보고, 관리자는 자기 밴드 곡을 넣는다.
-- 공연은 만든 밴드(space_id)에 그대로 있고, 초대받은 밴드에는 'x:밴드:공연' 이름으로 보인다.
create table public.gig_guests(
  space_id uuid not null references public.spaces(id) on delete cascade,
  gig_id text not null,
  guest uuid not null references public.spaces(id) on delete cascade,
  joined_at timestamptz not null default now(),
  primary key (space_id, gig_id, guest), check (guest <> space_id));
create index gig_guests_guest on public.gig_guests(guest);
create table public.gig_codes(
  code text primary key,
  space_id uuid not null references public.spaces(id) on delete cascade,
  gig_id text not null,
  created_at timestamptz not null default now(),
  unique (space_id, gig_id));
alter table public.gig_guests enable row level security;
alter table public.gig_codes enable row level security;
revoke all on public.gig_guests, public.gig_codes from public, anon, authenticated;

-- 셋리스트에 보일 곡 정보. 곡은 각 밴드에 있는 걸 그대로 읽어서 고치면 바로 바뀐다
create function hj.gig_song(sp uuid, sid text) returns jsonb language sql stable set search_path = '' as $$
  select jsonb_strip_nulls(jsonb_build_object('title', d.data->'title', 'artist', d.data->'artist', 'key', d.data->'key', 'bpm', d.data->'bpm', 'sec', d.data->'sec', 'yt', d.data->'yt', 'memo', d.data->'memo',
    'team', (select b.data->'name' from public.docs b where b.space_id = sp and b.col = 'bands' and b.id = d.data->>'band' and b.id <> 'all')))
  from public.docs d where d.space_id = sp and d.col = 'songs' and d.id = sid $$;
create function hj.gig_guest_names(sp uuid, g text) returns jsonb language sql stable set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', s.id, 'name', s.name) order by x.joined_at), '[]'::jsonb) from public.gig_guests x join public.spaces s on s.id = x.guest where x.space_id = sp and x.gig_id = g $$;
-- 초대한 쪽: 공연마다 초대한 밴드와, 그 밴드들이 넣은 곡
create function hj.gig_host(sp uuid) returns jsonb language sql stable set search_path = '' as $$
  select jsonb_build_object('guests', coalesce((select jsonb_object_agg(g, hj.gig_guest_names(sp, g)) from (select distinct gig_id g from public.gig_guests where space_id = sp) t), '{}'::jsonb),
    'xs', coalesce((select jsonb_object_agg(k, v) from (
      select distinct on (1) x.guest || '/' || (i->>'sid') as k, hj.gig_song(x.guest, i->>'sid') as v
      from public.gig_guests x join public.docs d on d.space_id = sp and d.col = 'gigs' and d.id = x.gig_id, jsonb_array_elements(case when jsonb_typeof(d.data->'items') = 'array' then d.data->'items' else '[]'::jsonb end) i
      where x.space_id = sp and i->>'gs' = x.guest::text and i ? 'sid') q where v is not null), '{}'::jsonb)) $$;
-- 초대받은 쪽: 남의 밴드 공연을 읽기용으로 만들어 준다. 그 밴드 멤버 정보는 안 나간다
create function hj.gig_visits(me uuid) returns jsonb language sql stable set search_path = '' as $$
  select coalesce(jsonb_object_agg('x:' || x.space_id || ':' || x.gig_id, jsonb_build_object('host', s.name, 'title', d.data->'title', 'date', d.data->'date', 'start', d.data->'start', 'venue', d.data->'venue', 'limit', d.data->'limit', 'bands', '["all"]'::jsonb,
    'guests', hj.gig_guest_names(x.space_id, x.gig_id), 'todo', coalesce(d.data->'todo', '[]'::jsonb),
    'items', coalesce((select jsonb_agg(case
        when i ? 'song' then jsonb_build_object('id', i->'id', 'gs', x.space_id, 'title', i->'title', 'sec', i->'sec', 'gn', s.name, 'x', hj.gig_song(x.space_id, i->>'song'))
        when i ? 'sid' then i || jsonb_build_object('x', hj.gig_song(x2.guest, i->>'sid'), 'gn', coalesce(s2.name, i->>'gn'))
        else i end order by n)
      from jsonb_array_elements(case when jsonb_typeof(d.data->'items') = 'array' then d.data->'items' else '[]'::jsonb end) with ordinality t(i, n)
      left join public.gig_guests x2 on x2.space_id = x.space_id and x2.gig_id = x.gig_id and x2.guest::text = i->>'gs' left join public.spaces s2 on s2.id = x2.guest
      where not (i ? 'song') or exists (select 1 from public.docs z where z.space_id = x.space_id and z.col = 'songs' and z.id = i->>'song')), '[]'::jsonb))), '{}'::jsonb)
  from public.gig_guests x join public.spaces s on s.id = x.space_id join public.docs d on d.space_id = x.space_id and d.col = 'gigs' and d.id = x.gig_id where x.guest = me $$;
revoke all on function hj.gig_song(uuid,text), hj.gig_guest_names(uuid,text), hj.gig_host(uuid), hj.gig_visits(uuid) from public;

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
    'docs', coalesce((select jsonb_object_agg(col, items) from (select col, jsonb_object_agg(id, data) items from public.docs where space_id = s.id group by col) t), '{}'::jsonb))
    || hj.gig_host(s.id) || jsonb_build_object('visits', hj.gig_visits(s.id));
end $$;

-- 초대 링크용 코드. 30일 지나면 새로 만든다
create function public.hj_gig_code(p_token text, p_id text) returns text language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); c text;
begin
  if p.role = 'member' then raise exception 'admin_only'; end if;
  if not exists (select 1 from public.docs where space_id = p.space_id and col = 'gigs' and id = p_id) then raise exception 'gone'; end if;
  insert into public.gig_codes as g (code, space_id, gig_id) values (hj.newcode(), p.space_id, p_id)
  on conflict (space_id, gig_id) do update set code = case when g.created_at < now() - interval '30 days' then excluded.code else g.code end, created_at = case when g.created_at < now() - interval '30 days' then now() else g.created_at end
  returning code into c;
  return c;
end $$;
create function hj.gig_coded(p_code text) returns public.gig_codes language sql stable set search_path = '' as $$
  select g.* from public.gig_codes g join public.docs d on d.space_id = g.space_id and d.col = 'gigs' and d.id = g.gig_id where g.code = p_code and g.created_at > now() - interval '30 days' $$;
revoke all on function hj.gig_coded(text) from public;
create function public.hj_gig_peek(p_code text) returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare g public.gig_codes := hj.gig_coded(p_code);
begin
  if auth.uid() is null then raise exception 'login'; end if;
  if g.code is null then raise exception 'gone'; end if;
  return (select jsonb_build_object('space', g.space_id, 'host', s.name, 'title', d.data->'title', 'date', d.data->'date', 'start', d.data->'start', 'venue', d.data->'venue',
    'in', (select coalesce(jsonb_agg(x.guest), '[]'::jsonb) from public.gig_guests x join public.people q on q.space_id = x.guest and q.user_id = auth.uid() and not q.kicked where x.space_id = g.space_id and x.gig_id = g.gig_id))
    from public.spaces s, public.docs d where s.id = g.space_id and d.space_id = g.space_id and d.col = 'gigs' and d.id = g.gig_id);
end $$;
create function hj.gig_add_guest(sp uuid, g text, who uuid) returns void language plpgsql set search_path = '' as $$
begin
  if sp = who then raise exception 'same_band'; end if;
  perform 1 from public.docs where space_id = sp and col = 'gigs' and id = g for update;
  if not found then raise exception 'gone'; end if;
  if (select count(*) from public.gig_guests where space_id = sp and gig_id = g) >= 20 or (select count(*) from public.gig_guests where guest = who) >= 50 then raise exception 'guest_full'; end if;
  insert into public.gig_guests(space_id, gig_id, guest) values (sp, g, who) on conflict do nothing;
end $$;
revoke all on function hj.gig_add_guest(uuid,text,uuid) from public;
-- 링크를 받은 밴드의 관리자가 받아들인다
create function public.hj_gig_join(p_token text, p_code text) returns text language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); g public.gig_codes := hj.gig_coded(p_code);
begin
  if p.role = 'member' then raise exception 'admin_only'; end if;
  if g.code is null then raise exception 'gone'; end if;
  perform hj.gig_add_guest(g.space_id, g.gig_id, p.space_id);
  return 'x:' || g.space_id || ':' || g.gig_id;
end $$;
-- 두 밴드 다 내가 관리자면 링크 없이 바로
create function public.hj_gig_own(p_token text, p_id text, p_val text) returns void language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); o public.people := hj.who(p_val);
begin
  if p.role = 'member' or o.role = 'member' then raise exception 'admin_only'; end if;
  perform hj.gig_add_guest(p.space_id, p_id, o.space_id);
end $$;
-- 초대한 쪽이 빼거나(p_val = 밴드), 초대받은 쪽이 빠진다(p_id = 'x:…'). 그 밴드가 넣은 곡도 빠진다
create function public.hj_gig_out(p_token text, p_id text, p_val text) returns void language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); sp uuid; g text; w text;
begin
  if p.role = 'member' then raise exception 'admin_only'; end if;
  if p_id like 'x:%' then sp := hj.pid(split_part(p_id, ':', 2)); g := substr(p_id, 40); w := p.space_id::text;
  else sp := p.space_id; g := p_id; w := p_val; end if;
  perform 1 from public.docs where space_id = sp and col = 'gigs' and id = g for update;
  delete from public.gig_guests where space_id = sp and gig_id = g and guest::text = w;
  if not found then return; end if;
  -- 빠진 밴드가 가진 옛 링크로 다시 못 들어오게
  if sp = p.space_id then delete from public.gig_codes where space_id = sp and gig_id = g; end if;
  update public.docs set data = jsonb_set(data, '{items}', (select coalesce(jsonb_agg(i order by n), '[]'::jsonb) from jsonb_array_elements(data->'items') with ordinality t(i, n) where i->>'gs' is distinct from w)), updated_at = now()
    where space_id = sp and col = 'gigs' and id = g and jsonb_typeof(data->'items') = 'array';
end $$;
-- 초대받은 밴드가 하는 일. 곡은 관리자, 챙길 것은 누구나. 남이 넣은 건 못 뺀다
create function public.hj_visit(p_token text, p_id text, p_val text, p_data jsonb) returns void language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); sp uuid := hj.pid(split_part(p_id, ':', 2)); g text := substr(p_id, 40); me text; f text := split_part(p_val, ':', 1); l jsonb; a jsonb;
begin
  me := p.space_id::text;
  if not exists (select 1 from public.gig_guests where space_id = sp and gig_id = g and guest = p.space_id) then raise exception 'gone'; end if;
  if f = 'items' and p.role = 'member' then raise exception 'admin_only'; end if;
  select data->f into l from public.docs where space_id = sp and col = 'gigs' and id = g for update;
  if not found then raise exception 'gone'; end if;
  if jsonb_typeof(l) is distinct from 'array' then l := '[]'::jsonb; end if;
  if p_val in ('items:add', 'todo:add') and jsonb_array_length(l) + jsonb_array_length(p_data) > 200 then raise exception 'space_full'; end if;
  if p_val = 'items:add' then
    select coalesce(jsonb_agg(jsonb_build_object('id', left(x->>'id', 40), 'gs', me, 'gn', (select name from public.spaces where id = p.space_id), 'sid', d.id, 'title', d.data->'title', 'sec', d.data->'sec') order by n), '[]'::jsonb) into a
      from jsonb_array_elements(p_data) with ordinality t(x, n) join public.docs d on d.space_id = p.space_id and d.col = 'songs' and d.id = x->>'sid'
      where not exists (select 1 from jsonb_array_elements(l) y where y->>'gs' = me and y->>'sid' = d.id or y->>'id' = x->>'id');
    l := l || a;
  elsif p_val in ('items:del', 'todo:del') then
    select coalesce(jsonb_agg(x order by n), '[]'::jsonb) into l from jsonb_array_elements(l) with ordinality t(x, n) where not (x->>'id' = p_data->>'id' and x->>'gs' is not distinct from me);
  elsif p_val = 'todo:add' then
    select coalesce(jsonb_agg(jsonb_build_object('id', left(x->>'id', 40), 't', left(x->>'t', 80), 'who', left(x->>'who', 40), 'done', coalesce(x->'done' = 'true'::jsonb, false), 'gs', me)), '[]'::jsonb) into a
      from jsonb_array_elements(p_data) x where x->>'t' is not null and x->>'id' is not null and not exists (select 1 from jsonb_array_elements(l) y where y->>'id' = x->>'id');
    l := l || a;
  elsif p_val = 'todo:set' then
    select coalesce(jsonb_agg(case when x->>'id' = p_data->>'id' then x || jsonb_build_object('done', coalesce(p_data->'done' = 'true'::jsonb, false)) else x end order by n), '[]'::jsonb) into l from jsonb_array_elements(l) with ordinality t(x, n);
  else raise exception 'invalid_argument'; end if;
  update public.docs set data = jsonb_set(data, array[f], l, true), updated_at = now() where space_id = sp and col = 'gigs' and id = g;
end $$;
revoke all on function public.hj_gig_code(text,text), public.hj_gig_peek(text), public.hj_gig_join(text,text), public.hj_gig_own(text,text,text), public.hj_gig_out(text,text,text), public.hj_visit(text,text,text,jsonb) from public, anon;
grant execute on function public.hj_gig_code(text,text), public.hj_gig_peek(text), public.hj_gig_join(text,text), public.hj_gig_own(text,text,text), public.hj_gig_out(text,text,text), public.hj_visit(text,text,text,jsonb) to authenticated;
