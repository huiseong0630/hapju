-- 92일 × 48칸 × 최대 100명 + 멤버 이름과 장소 투표. 다른 문서는 64 KiB 유지.
alter table public.docs
  drop constraint docs_data_check,
  add constraint docs_data_check check (
    jsonb_typeof(data) = 'object'
    and pg_column_size(data) < case when col = 'polls' then 524288 else 65536 end
  );
