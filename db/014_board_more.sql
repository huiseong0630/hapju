-- 게시판: 공동관리자도 탭 만들기, 이모지 반응, 멘션 알림
create table public.reacts(
  post_id uuid not null references public.posts(id) on delete cascade,
  person_id uuid not null references public.people(id) on delete cascade,
  emoji text not null check (char_length(emoji) between 1 and 16 and emoji !~ '[[:space:]가-힣ㄱ-ㅣ]' and octet_length(emoji) >= 3 and emoji !~ '[!-~]'),
  created_at timestamptz not null default clock_timestamp(),
  primary key (post_id, person_id, emoji));
create index reacts_person on public.reacts(person_id);
alter table public.reacts enable row level security;
revoke all on public.reacts from public, anon, authenticated;

create function hj.reacts(p_post uuid, p_me uuid) returns jsonb language sql stable set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object('e', emoji, 'who', who, 'mine', mine) order by first), '[]'::jsonb) from (
    select r.emoji, jsonb_agg(q.name order by r.created_at) as who, bool_or(r.person_id = p_me) as mine, min(r.created_at) as first
    from public.reacts r join public.people q on q.id = r.person_id where r.post_id = p_post and not q.kicked group by r.emoji) t $$;
revoke all on function hj.reacts(uuid,uuid) from public;

-- 누르면 달리고, 다시 누르면 빠진다
create function public.hj_react(p_token text, p_id text, p_val text) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); o uuid;
begin
  select id into o from public.posts where id = hj.pid(p_id) and space_id = p.space_id for update;
  if o is null then raise exception 'gone'; end if;
  delete from public.reacts where post_id = o and person_id = p.id and emoji = p_val;
  if found then return; end if;
  if (select count(*) from public.reacts where post_id = o and person_id = p.id) >= 8
    or not exists (select 1 from public.reacts where post_id = o and emoji = p_val) and (select count(distinct emoji) from public.reacts where post_id = o) >= 24 then raise exception 'react_full'; end if;
  begin insert into public.reacts(post_id, person_id, emoji) values (o, p.id, p_val);
  exception when check_violation or not_null_violation then raise exception 'bad_emoji'; end;
end $$;
revoke all on function public.hj_react(text,text,text) from public, anon;
grant execute on function public.hj_react(text,text,text) to authenticated;

create or replace function public.hj_board(p_token text, p_id text default '', p_val text default '') returns jsonb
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
        (select count(*) from public.comments where post_id = o.id) as n, hj.reacts(o.id, p.id) as re
      from public.posts o left join public.people q on q.id = o.person_id
      where o.page_id = pg and o.space_id = p.space_id and o.created_at < at order by o.created_at desc limit 20) x), '[]'::jsonb));
end $$;

create or replace function public.hj_post(p_token text, p_id text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); r jsonb;
begin
  select jsonb_build_object('id', o.id, 'page', o.page_id, 'body', o.body, 'at', o.created_at, 'edited', o.edited, 'by', coalesce(q.name, ''), 'here', q.id is not null and not q.kicked, 'mine', o.person_id = p.id, 're', hj.reacts(o.id, p.id),
    'comments', coalesce((select jsonb_agg(to_jsonb(x) order by x.at) from (
      select c.id, c.body, c.created_at as at, coalesce(w.name, '') as by, w.id is not null and not w.kicked as here, c.person_id = p.id as mine
      from public.comments c left join public.people w on w.id = c.person_id where c.post_id = o.id order by c.created_at desc limit 200) x), '[]'::jsonb)) into r
  from public.posts o left join public.people q on q.id = o.person_id where o.id = hj.pid(p_id) and o.space_id = p.space_id;
  if r is null then raise exception 'gone'; end if;
  return r;
end $$;

-- 만들기, 이름, 글쓰기 제한은 공동관리자도. 지우기는 남의 글까지 지워져서 리더만
create or replace function public.hj_page(p_token text, p_act text, p_id text, p_val text default '') returns uuid
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); g public.pages; n text := btrim(p_val); r uuid;
begin
  if p.role = 'member' then raise exception 'admin_only'; end if;
  if p_act = 'del' and p.role <> 'owner' then raise exception 'leader_only'; end if;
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

-- @이름 이 들어간 글이나 댓글을 쓰면 그 사람한테 알림. 긴 이름부터 찾아서 '주아'와 '주아 건반'을 헷갈리지 않는다
create function hj.mention() returns trigger language plpgsql security definer set search_path = '' as $$
declare t text; q record; l uuid[] := '{}';
begin
  begin
    if tg_op = 'DELETE' then delete from public.push_out where kind = 'mention' and key = old.id::text and sent_at is null; return null; end if;
    t := new.body;
    for q in select name, user_id from public.people where space_id = new.space_id and not kicked order by char_length(name) desc loop
      if position('@' || q.name in t) > 0 then t := replace(t, '@' || q.name, ' '); if q.user_id is not null then l := l || q.user_id; end if; end if;
    end loop;
    if l <> '{}' then
      insert into public.push_out(space_id, kind, key, docs, data, actor, to_users, due)
      values (new.space_id, 'mention', new.id::text, array[new.id::text], jsonb_build_object('text', left(new.body, 160), 'by', (select name from public.people where id = new.person_id)), auth.uid(), l, hj.due(null)) on conflict do nothing;
    end if;
  exception when others then raise warning 'mention: %', sqlerrm;
  end;
  return null;
end $$;
revoke all on function hj.mention() from public;
create trigger mention_post after insert or delete on public.posts for each row execute function hj.mention();
create trigger mention_comment after insert or delete on public.comments for each row execute function hj.mention();
