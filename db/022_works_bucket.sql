-- 작업물 파일. 공개 주소가 없고, 볼 수 있는 사람만 한 시간짜리 주소를 받는다.
insert into storage.buckets(id, name, public, file_size_limit, allowed_mime_types) values ('works','works',false,50000000,
  array['image/jpeg','audio/mpeg','audio/mp4','audio/aac','audio/wav','audio/ogg','audio/flac','audio/webm','video/mp4','video/quicktime','video/webm']) on conflict (id) do nothing;
create policy "works put" on storage.objects for insert to authenticated with check (bucket_id = 'works' and (storage.foldername(name))[1] = (select auth.uid())::text and public.hj_work_put(name));
create policy "works see" on storage.objects for select to authenticated using (bucket_id = 'works' and ((storage.foldername(name))[1] = (select auth.uid())::text or public.hj_work_ok(name)));
create policy "works delete own" on storage.objects for delete to authenticated using (bucket_id = 'works' and (storage.foldername(name))[1] = (select auth.uid())::text);
