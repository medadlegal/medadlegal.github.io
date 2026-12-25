-- =====================================================================
-- 10-lock-legacy-tables.sql — قفل ٤ جداول قديمة فاضية على الزائر
-- pages, page_sections, services, legal_areas
--
-- الحالة: الجداول دي فاضية (صفر صفوف)، ومفيش أي كود في الموقع ولا في
-- لوحة التحكم ولا في الـWorkers بيقراها (اتأكد بالبحث في الكود، ولا حتى
-- دالة public_content بتلمسها). كان الزائر (anon) عنده SELECT عليها،
-- فاتقفل بنفس وضع باقي الجداول: صلاحية الجدول + RLS، الاتنين بيرفضوا.
--
-- مش بنحذف جداول ولا صفوف — قفل بس.
-- الأدمن لسه شغال: authenticated عنده الصلاحيات، وسياسة *_admin_all
-- مربوطة بإيميل المستشار.
-- idempotent: ينفع يتنفذ أكتر من مرة.
-- =====================================================================

revoke all on public.pages         from anon;
revoke all on public.page_sections from anon;
revoke all on public.services      from anon;
revoke all on public.legal_areas   from anon;

drop policy if exists pages_public_read         on public.pages;
drop policy if exists page_sections_public_read on public.page_sections;
drop policy if exists services_public_read      on public.services;
drop policy if exists legal_areas_public_read   on public.legal_areas;

alter table public.pages         enable row level security;
alter table public.page_sections enable row level security;
alter table public.services      enable row level security;
alter table public.legal_areas   enable row level security;

grant select, insert, update, delete on public.pages         to authenticated;
grant select, insert, update, delete on public.page_sections to authenticated;
grant select, insert, update, delete on public.services      to authenticated;
grant select, insert, update, delete on public.legal_areas   to authenticated;
