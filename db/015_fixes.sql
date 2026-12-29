-- 써 보고 찾은 것 고치기: 되돌리면 원래 만든 사람 것으로, 셋리스트 동시에 옮기기, 고친 글의 멘션

-- 지운 걸 되돌리기로 다시 넣으면 처음 만든 사람 걸로 돌려준다
create table public.gone_docs(
  space_id uuid not null references public.spaces(id) on delete cascade,
  col text not null, id text not null,
  created_by uuid references public.people(id) on delete cascade,
  at timestamptz not null default now(),
  primary key (space_id, col, id));
alter table public.gone_docs enable row level security;
revoke all on public.gone_docs from public, anon, authenticated;
create function hj.keep_owner() returns trigger language plpgsql security definer set search_path = '' as $$
declare o uuid;
begin
  if tg_op = 'DELETE' then
    if old.created_by is not null and exists (select 1 from public.spaces where id = old.space_id) and exists (select 1 from public.people where id = old.created_by) then
      insert into public.gone_docs(space_id, col, id, created_by) values (old.space_id, old.col, old.id, old.created_by) on conflict (space_id, col, id) do update set created_by = excluded.created_by, at = now();
    end if;
    delete from public.gone_docs where space_id = old.space_id and at < now() - interval '1 day';
    return null;
  end if;
  select g.created_by into o from public.gone_docs g join public.people q on q.id = g.created_by and not q.kicked where g.space_id = new.space_id and g.col = new.col and g.id = new.id and g.at > now() - interval '1 hour';
  if o is not null then new.created_by := o; end if;
  return new;
end $$;
revoke all on function hj.keep_owner() from public;
create trigger keep_owner_del after delete on public.docs for each row execute function hj.keep_owner();
create trigger keep_owner_ins before insert on public.docs for each row execute function hj.keep_owner();

-- move: 한 줄만 어떤 줄 뒤로. 둘이 동시에 옮겨도 둘 다 남는다. 이미 있는 곡은 또 안 들어간다
create or replace function public.hj_item(p_token text, p_col text, p_id text, p_val text, p_data jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare p public.people := hj.who(p_token); l jsonb; f text := split_part(p_val, ':', 1); op text := split_part(p_val, ':', 2); k numeric;
begin
  if p_col <> 'gigs' or f not in ('items','todo') then raise exception 'invalid_argument'; end if;
  if f = 'items' and hj.locked(p, p_col, p_id) then raise exception 'locked'; end if;
  select data -> f into l from public.docs where space_id = p.space_id and col = p_col and id = p_id for update;
  if not found then return; end if;
  if jsonb_typeof(l) is distinct from 'array' then l := '[]'::jsonb; end if;
  if op = 'add' then l := l || (select coalesce(jsonb_agg(x order by n), '[]'::jsonb) from jsonb_array_elements(p_data) with ordinality t(x, n) where not (f = 'items' and x ? 'song' and exists (select 1 from jsonb_array_elements(l) y where y->>'song' = x->>'song')));
  elsif op = 'del' then l := (select coalesce(jsonb_agg(x order by n), '[]'::jsonb) from jsonb_array_elements(l) with ordinality t(x, n) where x->>'id' is distinct from p_data->>'id');
  elsif op = 'set' then l := (select coalesce(jsonb_agg(case when x->>'id' = p_data->>'id' then x || p_data else x end order by n), '[]'::jsonb) from jsonb_array_elements(l) with ordinality t(x, n));
  elsif op = 'move' then
    k := case when coalesce(p_data->>'after', '') = '' then 0 else coalesce((select n from jsonb_array_elements(l) with ordinality t(x, n) where x->>'id' = p_data->>'after' limit 1), 100000) end;
    l := (select coalesce(jsonb_agg(x order by case when x->>'id' = p_data->>'id' then k + 0.5 else n end), '[]'::jsonb) from jsonb_array_elements(l) with ordinality t(x, n));
  elsif op = 'sort' then l := (select coalesce(jsonb_agg(x order by coalesce(o.k, 100000), n), '[]'::jsonb) from jsonb_array_elements(l) with ordinality t(x, n) left join jsonb_array_elements_text(p_data) with ordinality o(i, k) on o.i = x->>'id');
  else raise exception 'invalid_argument'; end if;
  update public.docs set data = jsonb_set(data, array[f], l, true), updated_at = now() where space_id = p.space_id and col = p_col and id = p_id;
end $$;

-- 글을 고치면 아직 안 간 멘션 알림도 고친다. 이미 갔으면 새로 부른 사람한테만
create function hj.called(sp uuid, t text) returns uuid[] language plpgsql stable set search_path = '' as $$
declare q record; l uuid[] := '{}';
begin
  for q in select name, user_id from public.people where space_id = sp and not kicked order by char_length(name) desc loop
    if position('@' || q.name in t) > 0 then t := replace(t, '@' || q.name, ' '); if q.user_id is not null then l := l || q.user_id; end if; end if;
  end loop;
  return l;
end $$;
revoke all on function hj.called(uuid,text) from public;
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
    if l <> '{}' then
      insert into public.push_out(space_id, kind, key, docs, data, actor, to_users, due)
      values (new.space_id, 'mention', new.id::text, array[new.id::text], jsonb_build_object('text', left(new.body, 160), 'by', (select name from public.people where id = new.person_id)), auth.uid(), l, hj.due(null)) on conflict do nothing;
    end if;
  exception when others then raise warning 'mention: %', sqlerrm;
  end;
  return null;
end $$;
create trigger mention_edit after update of body on public.posts for each row when (old.body is distinct from new.body) execute function hj.mention();
