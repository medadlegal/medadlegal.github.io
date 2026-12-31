-- ------------------------------------------------------------
-- سجلات الزيارات: سياسة الاحتفاظ ٩٠ يوم
--
-- الحالة دلوقتي: سياسة الخصوصية بتقول إن سجلات الزيارات بتتحذف بعد ٩٠ يوم،
-- والتنفيذ الحالي جوّه الـ Edge Function (record-visit): بيمسح الأقدم من ٩٠ يوم
-- مع كل زيارة جديدة. المشكلة إن المسح ده بيتوقف لو مفيش زيارات، وبيعتمد على
-- إن الدالة شغالة.
--
-- الملف ده بيجهّز جوب مستقل (pg_cron) بيمسح الأقدم من ٩٠ يوم كل يوم.
-- **متفعّلش لحد ما المستشار يوافق.** السطر اللي بيفعّل الجدولة موجود في الآخر
-- ومعلّق (comment) عن قصد.
-- ------------------------------------------------------------

create or replace function public.purge_old_visits(p_days integer default 90)
returns integer
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  n integer;
begin
  if p_days is null or p_days < 1 then
    raise exception 'p_days لازم يكون >= 1';
  end if;
  delete from public.visit_events
   where created_at < now() - make_interval(days => p_days);
  get diagnostics n = row_count;
  return n;
end $$;

revoke all on function public.purge_old_visits(integer) from public;
revoke all on function public.purge_old_visits(integer) from anon, authenticated;
grant execute on function public.purge_old_visits(integer) to service_role;

-- تشغيل يدوي للتجربة (مش بيمسح غير اللي أقدم من ٩٠ يوم):
--   select public.purge_old_visits(90);

-- ------------------------------------------------------------
-- الجدولة — معلّقة لحد موافقة المستشار. شيل التعليق عن السطرين دول لما يقول "فعّل".
-- ------------------------------------------------------------
-- select cron.schedule('medad_visits_retention', '30 2 * * *',
--                       $cron$select public.purge_old_visits(90)$cron$);
-- select cron.unschedule('medad_visits_retention');  -- للإيقاف
