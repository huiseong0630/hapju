-- 1분마다 보낼 게 있을 때만 서버 함수를 깨우고, 저녁 7시(한국)에 내일 일정을 담는다. 테스트 DB에는 없는 확장이라 따로 둔다.
create extension if not exists pg_net with schema extensions;
create extension if not exists pg_cron;
create function hj.push_tick() returns void language plpgsql security definer set search_path = '' as $$
begin
  if exists (select 1 from public.push_out where sent_at is null and due <= now()) then
    perform net.http_post(url := 'https://shhtqjffzmnertifgopv.supabase.co/functions/v1/push', body := '{}'::jsonb, timeout_milliseconds := 20000);
  end if;
end $$;
revoke all on function hj.push_tick() from public;
select cron.schedule('hapju-push', '* * * * *', 'select hj.push_tick()');
select cron.schedule('hapju-eve', '0 10 * * *', 'select hj.push_eve()');
select cron.schedule('hapju-cron-clean', '30 18 * * *', $$delete from cron.job_run_details where end_time < now() - interval '2 days'$$);
