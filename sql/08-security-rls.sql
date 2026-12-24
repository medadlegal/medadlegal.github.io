-- =====================================================================
-- 08-security-rls.sql — مصفوفة الصلاحيات + تثبيت RLS (مِداد)
-- آخر تحديث: ٢٤ ديسمبر ٢٠٢٦
--
-- الفكرة: المستشار هو المالك الوحيد. كل حاجة تانية إما زائر (anon) أو
-- مستخدم مسجّل (authenticated). الحماية على مستويين:
--   ١) GRANT على الجدول نفسه — من غير grant، Postgres بيرفض قبل ما RLS تشتغل.
--   ٢) RLS policy — بتحدد الصفوف المسموح بيها.
--
-- الملف ده idempotent: ينفع يتنفذ أكتر من مرة، ومش بيحذف أي policy شغالة.
-- نفّذه بعد نسخة احتياطية (tools: /workspace/backups/medad-db-*.json).
-- =====================================================================

-- ---------------------------------------------------------------------
-- ١) المالك: تعريف واحد للأدمن على مستوى القاعدة
--    is_admin() = app_config.admin_uid == auth.uid()
--    جدول app_config مفيهوش أي policy → مفيش anon ولا authenticated يقدر
--    يقراه أو يكتبه؛ بيتعدل من SQL/service_role بس.
-- ---------------------------------------------------------------------
comment on table public.app_config is
  'إعدادات حساسة (admin_uid). مفيش RLS policies على الجدول ده بقصد: لا anon ولا authenticated يقرأ أو يكتب. التعديل من SQL Editor / service_role فقط.';

create or replace function public.is_admin()
returns boolean
language sql
stable
security definer
set search_path to 'public', 'pg_temp'
as $function$
  select exists (
    select 1 from public.app_config c
    where c.key = 'admin_uid' and c.value <> ''
      and lower(c.value) = auth.uid()::text
  );
$function$;

revoke all on function public.is_admin() from public;
grant execute on function public.is_admin() to authenticated, anon;

-- ---------------------------------------------------------------------
-- ٢) منع تصعيد الصلاحيات من جدول profiles
--    عمود role للعرض فقط، و is_admin() مش بيقراه. مفيش policy للتعديل
--    أصلًا، وده تأكيد إضافي على مستوى القاعدة.
-- ---------------------------------------------------------------------
create or replace function public.profiles_guard_role()
returns trigger
language plpgsql
security definer
set search_path to 'public', 'pg_temp'
as $function$
begin
  if new.role is distinct from old.role and not public.is_admin() then
    raise exception 'تغيير الدور مسموح للمالك فقط' using errcode = '42501';
  end if;
  return new;
end;
$function$;

drop trigger if exists profiles_guard_role_trg on public.profiles;
create trigger profiles_guard_role_trg
  before update on public.profiles
  for each row execute function public.profiles_guard_role();

-- ---------------------------------------------------------------------
-- ٣) الزائر (anon): قراءة المحتوى العام بس، وإرسال نموذجين بس
-- ---------------------------------------------------------------------
revoke all on public.articles, public.library_files, public.site_blocks,
  public.site_settings, public.contact_links, public.faqs, public.legal_areas,
  public.pages, public.page_sections, public.services, public.testimonials,
  public.menus, public.lawyer, public.consult_types, public.availability_hours,
  public.availability_blocks, public.reels_config, public.home_sections,
  public.home_items, public.media
  from anon;

grant select on public.articles, public.library_files, public.site_blocks,
  public.site_settings, public.contact_links, public.faqs, public.legal_areas,
  public.pages, public.page_sections, public.services, public.testimonials,
  public.menus, public.lawyer, public.consult_types, public.availability_hours,
  public.availability_blocks, public.reels_config, public.home_sections,
  public.home_items
  to anon;

-- النموذجان العامان: إدخال بس، وبشرط الموافقة
grant insert on public.consultation_requests, public.contact_messages to anon;

-- الجداول الحساسة: مفيش أي grant للزائر
revoke all on public.bookings, public.visit_events, public.visitor_stats,
  public.visits_monthly, public.auto_topics, public.auto_jobs, public.auto_assets,
  public.auto_reviews, public.auto_publications, public.auto_settings,
  public.article_revisions, public.site_block_versions, public.audit_log,
  public.profiles, public.app_config, public.topic_approvals, public.topic_log,
  public.topic_proposals, public.topic_proposals, public.needs_facts
  from anon;

-- ---------------------------------------------------------------------
-- ٤) RLS policies — تثبيت الشكل المطلوب (لو مش موجود ينشأ، ولو موجود مايتلمسش)
-- ---------------------------------------------------------------------
-- articles: الزائر يقرأ المنشور وغير المؤرشف بس
drop policy if exists articles_public_read on public.articles;
create policy articles_public_read on public.articles
  for select to anon, authenticated
  using (published is true and archived_at is null);

-- articles / library_files / site_blocks / site_settings / contact_links:
-- الكتابة للأدمن فقط
do $$
declare t text;
begin
  foreach t in array array['articles','library_files','site_blocks','site_settings',
                           'contact_links','article_revisions','site_block_versions',
                           'bookings','visit_events','visitor_stats','auto_jobs',
                           'auto_publications','auto_topics','auto_assets',
                           'auto_reviews','auto_settings']
  loop
    execute format('drop policy if exists %I on public.%I', t || '_admin_all', t);
    execute format('create policy %I on public.%I for all to authenticated using (public.is_admin()) with check (public.is_admin())', t || '_admin_all', t);
  end loop;
end $$;

-- site_blocks: الزائر يقرأ الظاهر بس
drop policy if exists site_blocks_public_read on public.site_blocks;
create policy site_blocks_public_read on public.site_blocks
  for select to anon using (visible);

-- site_settings: الزائر يقرأ العام بس
drop policy if exists site_settings_public_read on public.site_settings;
create policy site_settings_public_read on public.site_settings
  for select to anon using (is_public is true);

-- library_files: الزائر يقرأ المنشور بس
drop policy if exists library_files_public_read on public.library_files;
create policy library_files_public_read on public.library_files
  for select to anon, authenticated using (published is true);

-- contact_links: الزائر يقرأ الظاهر بس
drop policy if exists contact_links_public_read on public.contact_links;
create policy contact_links_public_read on public.contact_links
  for select to anon, authenticated using (published is true);

-- النموذجان العامان: إدخال بموافقة صريحة فقط
drop policy if exists consult_public_insert on public.consultation_requests;
create policy consult_public_insert on public.consultation_requests
  for insert to anon with check (consent = true);

drop policy if exists contact_public_insert on public.contact_messages;
create policy contact_public_insert on public.contact_messages
  for insert to anon with check (consent = true);

-- profiles: المستخدم يقرأ ملفه بس
drop policy if exists profiles_self_read on public.profiles;
create policy profiles_self_read on public.profiles
  for select to authenticated using (auth.uid() = user_id);

-- ---------------------------------------------------------------------
-- ٥) فحص سريع بعد التنفيذ (شغّله واقرأ النتيجة)
-- ---------------------------------------------------------------------
-- select tablename, rowsecurity from pg_tables where schemaname='public' and not rowsecurity;
-- select table_name, string_agg(privilege_type, ',') from information_schema.role_table_grants
--   where grantee='anon' and table_schema='public' group by table_name order by table_name;
