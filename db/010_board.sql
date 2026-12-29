-- 밴드 안에서 상세 정보 보여주기(본인이 밴드마다 켠다)와 게시판
alter table public.people add column if not exists share boolean not null default false;

create table public.pages(
  id uuid primary key default gen_random_uuid(),
  space_id uuid not null references public.spaces(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 12),
  admin_only boolean not null default false,
  created_at timestamptz not null default clock_timestamp());
create index pages_space on public.pages(space_id, created_at);
create table public.posts(
  id uuid primary key default gen_random_uuid(),
  page_id uuid not null references public.pages(id) on delete cascade,
  space_id uuid not null references public.spaces(id) on delete cascade,
  person_id uuid references public.people(id) on delete set null,
  body text not null check (char_length(body) between 1 and 3000),
  created_at timestamptz not null default clock_timestamp(),
  edited boolean not null default false);
create index posts_page on public.posts(page_id, created_at desc, id);
create index posts_space on public.posts(space_id, created_at desc);
create index posts_person on public.posts(person_id, created_at desc);
create table public.comments(
  id uuid primary key default gen_random_uuid(),
  post_id uuid not null references public.posts(id) on delete cascade,
  space_id uuid not null references public.spaces(id) on delete cascade,
  person_id uuid references public.people(id) on delete set null,
  body text not null check (char_length(body) between 1 and 500),
  created_at timestamptz not null default clock_timestamp());
create index comments_post on public.comments(post_id, created_at);
create index comments_space on public.comments(space_id, created_at desc);
create index comments_person on public.comments(person_id, created_at desc);
alter table public.pages enable row level security;
alter table public.posts enable row level security;
alter table public.comments enable row level security;
revoke all on public.pages, public.posts, public.comments from public, anon, authenticated;

-- 공지는 원래 있던 notices를 그대로 쓰고, 사담은 밴드마다 하나씩 만들어 둔다
insert into public.pages(space_id, name) select id, '사담' from public.spaces;
create function hj.first_page() returns trigger language plpgsql security definer set search_path = '' as $$
begin insert into public.pages(space_id, name) values (new.id, '사담'); return new; end $$;
revoke all on function hj.first_page() from public;
create trigger first_page after insert on public.spaces for each row execute function hj.first_page();

create function public.hj_share(p_token text, p_val text) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token);
begin update public.people set share = (p_val = 'on') where id = p.id; end $$;

create function hj.pid(t text) returns uuid language sql immutable set search_path = '' as $$
  select case when t ~ '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$' then t::uuid end $$;
revoke all on function hj.pid(text) from public;

create function public.hj_board(p_token text, p_id text default '', p_val text default '') returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); pg uuid := hj.pid(p_id); at timestamptz := coalesce(nullif(p_val, '')::timestamptz, 'infinity');
begin
  return jsonb_build_object(
    'pages', coalesce((select jsonb_agg(jsonb_build_object('id', g.id, 'name', g.name, 'admin', g.admin_only, 'n', (select count(*) from public.posts where page_id = g.id),
      'at', greatest((select max(created_at) from public.posts where page_id = g.id and person_id is distinct from p.id),
                     (select max(c.created_at) from public.comments c join public.posts o on o.id = c.post_id where o.page_id = g.id and c.person_id is distinct from p.id))) order by g.created_at)
      from public.pages g where g.space_id = p.space_id), '[]'::jsonb),
    'posts', coalesce((select jsonb_agg(to_jsonb(x) order by x.at desc) from (
      select o.id, o.body, o.created_at as at, o.edited, coalesce(q.name, '') as by, q.id is not null and not q.kicked as here, o.person_id = p.id as mine,
        (select count(*) from public.comments where post_id = o.id) as n
      from public.posts o left join public.people q on q.id = o.person_id
      where o.page_id = pg and o.space_id = p.space_id and o.created_at < at order by o.created_at desc limit 20) x), '[]'::jsonb));
end $$;

create function public.hj_post(p_token text, p_id text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); r jsonb;
begin
  select jsonb_build_object('id', o.id, 'page', o.page_id, 'body', o.body, 'at', o.created_at, 'edited', o.edited, 'by', coalesce(q.name, ''), 'here', q.id is not null and not q.kicked, 'mine', o.person_id = p.id,
    'comments', coalesce((select jsonb_agg(to_jsonb(x) order by x.at) from (
      select c.id, c.body, c.created_at as at, coalesce(w.name, '') as by, w.id is not null and not w.kicked as here, c.person_id = p.id as mine
      from public.comments c left join public.people w on w.id = c.person_id where c.post_id = o.id order by c.created_at desc limit 200) x), '[]'::jsonb)) into r
  from public.posts o left join public.people q on q.id = o.person_id where o.id = hj.pid(p_id) and o.space_id = p.space_id;
  if r is null then raise exception 'gone'; end if;
  return r;
end $$;

-- p_act: post(p_id=탭), edit·del(p_id=글), comment(p_id=글), uncomment(p_id=댓글)
create function public.hj_write(p_token text, p_act text, p_id text, p_val text default '') returns uuid
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); i uuid := hj.pid(p_id); g public.pages; o public.posts; c public.comments; t text := btrim(p_val, E' \n\r\t'); r uuid;
begin
  if p_act in ('post','comment') then
    if (select count(*) from public.posts where person_id = p.id and created_at > now() - interval '1 minute')
     + (select count(*) from public.comments where person_id = p.id and created_at > now() - interval '1 minute') >= 20 then raise exception 'slow_down'; end if;
  end if;
  if p_act in ('post','edit','comment') and (t is null or char_length(t) not between 1 and case when p_act = 'comment' then 500 else 3000 end) then raise exception 'bad_text'; end if;
  if p_act = 'post' then
    select * into g from public.pages where id = i and space_id = p.space_id for share;
    if g.id is null then raise exception 'gone'; end if;
    if g.admin_only and p.role = 'member' then raise exception 'admin_only'; end if;
    if (select count(*) from public.posts where space_id = p.space_id) >= 5000 then raise exception 'board_full'; end if;
    insert into public.posts(page_id, space_id, person_id, body) values (g.id, p.space_id, p.id, t) returning id into r;
    return r;
  end if;
  if p_act = 'uncomment' then
    select * into c from public.comments where id = i and space_id = p.space_id;
    if c.id is null then return null; end if;
    if c.person_id is distinct from p.id and p.role = 'member' then raise exception 'not_yours'; end if;
    delete from public.comments where id = c.id; return c.post_id;
  end if;
  select * into o from public.posts where id = i and space_id = p.space_id for update;
  if o.id is null then raise exception 'gone'; end if;
  if p_act = 'comment' then
    if (select count(*) from public.comments where post_id = o.id) >= 200 then raise exception 'board_full'; end if;
    insert into public.comments(post_id, space_id, person_id, body) values (o.id, p.space_id, p.id, t);
  elsif p_act = 'edit' then
    if o.person_id is distinct from p.id then raise exception 'not_yours'; end if;
    update public.posts set body = t, edited = true where id = o.id;
  elsif p_act = 'del' then
    if o.person_id is distinct from p.id and p.role = 'member' then raise exception 'not_yours'; end if;
    delete from public.posts where id = o.id;
  else raise exception 'invalid_argument'; end if;
  return o.id;
end $$;

-- 탭은 리더만: add(p_val=이름), rename, lock(p_val=on이면 관리자만 글쓰기), del
create function public.hj_page(p_token text, p_act text, p_id text, p_val text default '') returns uuid
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); g public.pages; n text := btrim(p_val); r uuid;
begin
  if p.role <> 'owner' then raise exception 'leader_only'; end if;
  perform 1 from public.spaces where id = p.space_id for update;
  if p_act in ('add','rename') then
    if n is null or char_length(n) not between 1 and 12 then raise exception 'bad_text'; end if;
    if n = '공지' or exists (select 1 from public.pages where space_id = p.space_id and name = n and id is distinct from hj.pid(p_id)) then raise exception 'page_name'; end if;
  end if;
  if p_act = 'add' then
    if (select count(*) from public.pages where space_id = p.space_id) >= 12 then raise exception 'page_full'; end if;
    insert into public.pages(space_id, name) values (p.space_id, n) returning id into r; return r;
  end if;
  select * into g from public.pages where id = hj.pid(p_id) and space_id = p.space_id;
  if g.id is null then raise exception 'gone'; end if;
  if p_act = 'rename' then update public.pages set name = n where id = g.id;
  elsif p_act = 'lock' then update public.pages set admin_only = (p_val = 'on') where id = g.id;
  elsif p_act = 'del' then delete from public.pages where id = g.id;
  else raise exception 'invalid_argument'; end if;
  return g.id;
end $$;

revoke all on function public.hj_share(text,text), public.hj_board(text,text,text), public.hj_post(text,text), public.hj_write(text,text,text,text), public.hj_page(text,text,text,text) from public, anon;
grant execute on function public.hj_share(text,text), public.hj_board(text,text,text), public.hj_post(text,text), public.hj_write(text,text,text,text), public.hj_page(text,text,text,text) to authenticated;

-- 상세 정보는 본인이 이 밴드에서 켰을 때만, 이 밴드 사람한테만 나간다
create or replace function public.hj_load(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); s public.spaces;
begin
  select * into s from public.spaces where id = p.space_id;
  return jsonb_build_object('team', s.name, 'topic', s.id, 'code', case when p.role <> 'member' then s.code end,
    'me', jsonb_build_object('id', p.id, 'name', p.name, 'role', p.role, 'share', p.share),
    'people', (select jsonb_agg(jsonb_build_object('id', q.id, 'name', q.name, 'role', q.role, 'part', q.part, 'photo', f.photo)
      || case when q.share and f.user_id is not null then jsonb_build_object('info', f.details - 'part') else '{}'::jsonb end order by q.joined_at)
      from public.people q left join public.profiles f on f.user_id = q.user_id where q.space_id = s.id and not q.kicked),
    'board', greatest((select max(created_at) from public.posts where space_id = s.id and person_id is distinct from p.id), (select max(created_at) from public.comments where space_id = s.id and person_id is distinct from p.id)),
    'own', coalesce((select jsonb_agg(col || '/' || id) from public.docs where space_id = s.id and created_by = p.id), '[]'::jsonb),
    'docs', coalesce((select jsonb_object_agg(col, items) from (select col, jsonb_object_agg(id, data) items from public.docs where space_id = s.id group by col) t), '{}'::jsonb));
end $$;
