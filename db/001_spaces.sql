create table public.spaces (id uuid primary key default gen_random_uuid(), code text not null unique, created_at timestamptz not null default now());
create table public.docs (space_id uuid not null references public.spaces(id) on delete cascade, col text not null check (col in ('bands','events','songs','gigs','polls')), id text not null check (id ~ '^[A-Za-z0-9_-]{1,40}$'), data jsonb not null check (jsonb_typeof(data) = 'object' and pg_column_size(data) < 65536), updated_at timestamptz not null default now(), primary key (space_id, col, id));
alter table public.spaces enable row level security; alter table public.docs enable row level security;
create schema if not exists hj;
create function hj.merge(a jsonb, b jsonb) returns jsonb language plpgsql immutable set search_path = '' as $$
declare k text; v jsonb; r jsonb := case when jsonb_typeof(a) = 'object' then a else '{}'::jsonb end;
begin
  for k, v in select * from jsonb_each(b) loop
    if jsonb_typeof(v) = 'object' then r := jsonb_set(r, array[k], hj.merge(r -> k, v), true); else r := jsonb_set(r, array[k], v, true); end if;
  end loop; return r;
end $$;
create function hj.sid(p_code text) returns uuid language sql as 'select null::uuid';
create function public.hj_create() returns text language sql as 'select null::text';
create function public.hj_load(p_code text) returns jsonb language sql as 'select null::jsonb';
create function public.hj_put(p_code text, p_col text, p_id text, p_data jsonb) returns void language sql as 'select';
create function public.hj_patch(p_code text, p_col text, p_id text, p_data jsonb) returns void language sql as 'select';
create function public.hj_del(p_code text, p_col text, p_id text) returns void language sql as 'select';
