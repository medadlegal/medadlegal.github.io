-- ============================================================
--  مِداد — قراءة رسائل وطلبات التواصل للأدمن فقط (للبحث في اللوحة)
--  الجدولين مالهمش صلاحية select للأدمن أصلًا، وبدل ما نوسّع صلاحيات
--  الجداول، الدالة دي بترجّع الصفوف للأدمن هو بس (is_admin()).
--  آمن للتشغيل أكتر من مرة.
-- ============================================================
begin;

create or replace function public.admin_search_messages(p_limit int default 200)
returns table (
  kind        text,
  id          uuid,
  name        text,
  phone       text,
  email       text,
  subject     text,
  message     text,
  created_at  timestamptz
)
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  with gate as (select public.is_admin() as ok)
  select 'طلب استشارة'::text, r.id, r.name, r.phone, r.email, r.subject, r.message, r.created_at
    from public.consultation_requests r, gate g
   where g.ok
  union all
  select 'رسالة تواصل'::text, m.id, m.name, m.phone, m.email, null::text, m.message, m.created_at
    from public.contact_messages m, gate g
   where g.ok
   order by created_at desc
   limit least(greatest(coalesce(p_limit, 200), 1), 500);
$$;

revoke all on function public.admin_search_messages(int) from public;
revoke all on function public.admin_search_messages(int) from anon;
grant execute on function public.admin_search_messages(int) to authenticated;

commit;
