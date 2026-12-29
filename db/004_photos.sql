-- 프사 저장소: 누구나 보고, 자기 폴더(내 계정 id)에만 올리고 지운다
insert into storage.buckets(id, name, public, file_size_limit, allowed_mime_types) values ('faces','faces',true,204800,array['image/jpeg']) on conflict (id) do nothing;
create policy "faces insert own" on storage.objects for insert to authenticated with check (bucket_id = 'faces' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy "faces select own" on storage.objects for select to authenticated using (bucket_id = 'faces' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy "faces delete own" on storage.objects for delete to authenticated using (bucket_id = 'faces' and (storage.foldername(name))[1] = (select auth.uid())::text);
