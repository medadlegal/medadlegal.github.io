-- ============================================================
--  مِداد — تشغيل إشعار الحجز لحظة وصول الطلب
--  bookings INSERT → pg_net → Worker (medad-push) → Web Push للتطبيق.
--  المفتاح والعنوان في public.push_config (مفيش قراءة ليه من anon).
--  آمن للتشغيل أكتر من مرة.
-- ============================================================
begin;

create extension if not exists pg_net;

create or replace function public.push_on_new_booking()
returns trigger
language plpgsql
security definer
set search_path = public, net, pg_temp
as $$
declare
  v_url text;
  v_key text;
begin
  select value into v_url from public.push_config where key = 'worker_url';
  select value into v_key from public.push_config where key = 'worker_key';
  if v_url is null or v_key is null then
    return new;
  end if;

  perform net.http_post(
    url := v_url,
    headers := jsonb_build_object('Content-Type', 'application/json', 'x-medad-key', v_key),
    body := jsonb_build_object(
      'kind', 'booking',
      'id', new.id,
      'name', new.name,
      'phone', new.phone,
      'service', new.service,
      'day', new.day,
      'slot', new.slot
    ),
    timeout_milliseconds := 5000
  );
  return new;
exception when others then
  -- الإشعار ما يفشّلش الحجز نفسه أبدًا
  return new;
end $$;

revoke all on function public.push_on_new_booking() from public;

drop trigger if exists bookings_push_notify on public.bookings;
create trigger bookings_push_notify after insert on public.bookings
  for each row execute function public.push_on_new_booking();

commit;
