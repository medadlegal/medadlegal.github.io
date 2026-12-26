-- ============================================================
--  مِداد — إشعار طلب الاستشارة لحظة وصوله (نفس مسار الحجز المجاني)
--  consultation_requests INSERT → pg_net → Worker (medad-push) → Web Push
--  المفتاح والعنوان في public.push_config (مفيش قراءة ليه من anon).
--  آمن للتشغيل أكتر من مرة. مش بيلمس أي صلاحيات ولا أي جدول تاني.
-- ============================================================
begin;

create extension if not exists pg_net;

create or replace function public.push_on_new_consultation()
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
      'title', 'طلب استشارة جديد',
      'body', coalesce(new.subject, 'ملف جديد من الموقع') ||
              case when new.phone is not null then ' — ' || new.phone else ' — من غير رقم' end,
      'url', '/admin/',
      'tag', 'medad-consultation'
    ),
    timeout_milliseconds := 5000
  );
  return new;
exception when others then
  -- الإشعار ما يفشّلش الطلب نفسه أبدًا
  return new;
end $$;

revoke all on function public.push_on_new_consultation() from public;

drop trigger if exists consults_push_notify on public.consultation_requests;
create trigger consults_push_notify after insert on public.consultation_requests
  for each row execute function public.push_on_new_consultation();

commit;
