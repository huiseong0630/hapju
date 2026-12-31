-- 신고, 차단, 약관 동의.
-- 신고는 그 밴드 관리자와 앱 만든 사람(hj.makers)이 본다. 신고당한 본인한테는 안 보이고, 신고한 사람이 누구인지는 아무한테도 안 내보낸다. 처리하면 신고 기록은 지운다.
create table hj.agrees(user_id uuid primary key references auth.users(id) on delete cascade, ver int not null, at timestamptz not null default now());
create table hj.blocks(
  user_id uuid not null references auth.users(id) on delete cascade,
  target uuid not null references auth.users(id) on delete cascade,
  at timestamptz not null default now(),
  primary key (user_id, target), check (user_id <> target));
create index blocks_target on hj.blocks(target);
create table hj.reports(
  id uuid primary key default gen_random_uuid(),
  space_id uuid not null references public.spaces(id) on delete cascade,
  kind text not null check (kind in ('post','comment','person')),
  item uuid not null,
  person_id uuid references public.people(id) on delete cascade,
  by_user uuid references auth.users(id) on delete cascade,
  why text not null check (why in ('bully','sexual','private','spam','etc')),
  more text not null default '' check (char_length(more) <= 300),
  body text not null default '',
  at timestamptz not null default now(),
  unique (by_user, kind, item));
create index reports_space on hj.reports(space_id, at);
create index reports_person on hj.reports(person_id);
alter table hj.agrees enable row level security;
alter table hj.blocks enable row level security;
alter table hj.reports enable row level security;
revoke all on hj.agrees, hj.blocks, hj.reports from public, anon, authenticated;

-- 이 사람이 처리할 수 있는 신고
create function hj.my_reports(p public.people) returns setof hj.reports language sql stable set search_path = '' as $$
  select r.* from hj.reports r left join public.people t on t.id = r.person_id
  where ((r.space_id = p.space_id and p.role <> 'member') or exists (select 1 from hj.makers where user_id = p.user_id))
    and t.user_id is distinct from p.user_id $$;
revoke all on function hj.my_reports(public.people) from public;

create function public.hj_safe(p_token text, p_act text, p_id text default '', p_data jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); i uuid := hj.pid(p_id); t public.people; r hj.reports; k text := p_data->>'kind'; b text := '';
begin
  if p_act = 'load' then
    return jsonb_build_object('agree', exists (select 1 from hj.agrees where user_id = p.user_id and ver >= 1),
      'blocks', coalesce((select jsonb_agg(jsonb_build_object('id', q.id, 'name', q.name, 'here', not q.kicked)) from hj.blocks x join public.people q on q.user_id = x.target where x.user_id = p.user_id and q.space_id = p.space_id), '[]'::jsonb),
      'n', (select count(*) from hj.my_reports(p)));
  elsif p_act = 'agree' then
    insert into hj.agrees(user_id, ver) values (p.user_id, 1) on conflict (user_id) do update set ver = 1, at = now();
  elsif p_act = 'report' then
    if k = 'post' then select o.body, o.person_id into b, t.id from public.posts o where o.id = i and o.space_id = p.space_id;
    elsif k = 'comment' then select c.body, c.person_id into b, t.id from public.comments c where c.id = i and c.space_id = p.space_id;
    elsif k = 'person' then select '', q.id into b, t.id from public.people q where q.id = i and q.space_id = p.space_id and not q.kicked;
    else raise exception 'invalid_argument'; end if;
    if not found then raise exception 'gone'; end if;
    select * into t from public.people where id = t.id;
    if t.user_id = p.user_id then raise exception 'not_allowed'; end if;
    if (select count(*) from hj.reports where by_user = p.user_id) >= 30 then raise exception 'slow_down'; end if;
    insert into hj.reports(space_id, kind, item, person_id, by_user, why, more, body)
      values (p.space_id, k, i, t.id, p.user_id, p_data->>'why', left(btrim(coalesce(p_data->>'more', '')), 300), b)
      on conflict (by_user, kind, item) do update set why = excluded.why, more = excluded.more, body = excluded.body, at = now();
    if p_data->>'block' = 'true' and t.user_id is not null then insert into hj.blocks(user_id, target) values (p.user_id, t.user_id) on conflict do nothing; end if;
  elsif p_act in ('block','unblock') then
    select * into t from public.people where id = i and space_id = p.space_id;
    if t.user_id is null then raise exception 'gone'; end if;
    if t.user_id = p.user_id then raise exception 'not_allowed'; end if;
    if p_act = 'block' then insert into hj.blocks(user_id, target) values (p.user_id, t.user_id) on conflict do nothing;
    else delete from hj.blocks where user_id = p.user_id and target = t.user_id; end if;
  elsif p_act = 'list' then
    return coalesce((select jsonb_agg(to_jsonb(x) order by x.at) from (
      select m.id, m.kind, m.why, m.more, m.body, m.at, coalesce(q.name, '') as name, case when m.space_id <> p.space_id then s.name end as band,
        case m.kind when 'post' then exists (select 1 from public.posts where id = m.item) when 'comment' then exists (select 1 from public.comments where id = m.item) else false end as live
      from hj.my_reports(p) m join public.spaces s on s.id = m.space_id left join public.people q on q.id = m.person_id order by m.at limit 50) x), '[]'::jsonb);
  elsif p_act in ('del','ok') then
    select * into r from hj.my_reports(p) m where m.id = i;
    if r.id is null then raise exception 'gone'; end if;
    if p_act = 'del' then
      if r.kind = 'post' then delete from public.posts where id = r.item;
      elsif r.kind = 'comment' then delete from public.comments where id = r.item;
      else raise exception 'invalid_argument'; end if;
    end if;
    delete from hj.reports where kind = r.kind and item = r.item;
  else raise exception 'invalid_argument'; end if;
  return '{}'::jsonb;
end $$;
revoke all on function public.hj_safe(text, text, text, jsonb) from public, anon;
grant execute on function public.hj_safe(text, text, text, jsonb) to authenticated;

-- 나를 차단한 사람한테는 부르는 알림이 안 간다
create or replace function hj.mention() returns trigger language plpgsql security definer set search_path = '' as $$
declare l uuid[]; w boolean := false;
begin
  begin
    if tg_op = 'DELETE' then delete from public.push_out where kind = 'mention' and key = old.id::text and sent_at is null; return null; end if;
    l := hj.called(new.space_id, new.body);
    if tg_op = 'UPDATE' then
      delete from public.push_out where kind = 'mention' and key = new.id::text and sent_at is null;
      w := found;
      if not w then l := array(select unnest(l) except select unnest(hj.called(new.space_id, old.body))); end if;
    end if;
    l := array(select unnest(l) except select b.user_id from hj.blocks b where b.target = auth.uid());
    if l <> '{}' then
      insert into public.push_out(space_id, kind, key, docs, data, actor, to_users, due)
      values (new.space_id, 'mention', new.id::text, array[new.id::text], jsonb_build_object('text', left(new.body, 160), 'by', (select name from public.people where id = new.person_id)), auth.uid(), l, hj.due(null)) on conflict do nothing;
    end if;
  exception when others then raise warning 'mention: %', sqlerrm;
  end;
  return null;
end $$;
