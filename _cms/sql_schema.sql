-- ============================================================
-- 04) محتوى الموقع بالكامل من لوحة التحكم
--     ملف واحد: بينشئ الجداول والسياسات ودالة القراءة العامة،
--     وبعدين بيحط المحتوى الحالي كقيمة ابتدائية.
--     آمن يتنفذ أكتر من مرة: ما بيمسحش أي حاجة، وما بيكتبش فوق
--     أي تعديل عملته من اللوحة.
--     يتنفذ بعد 00-all-in-one.sql (أو 01 + 03) وبعد سطر admin_uid.
-- ============================================================
begin;

-- 0) تأكد إن الأساس موجود
do $$
begin
  if not exists (select 1 from information_schema.tables
                 where table_schema = 'public' and table_name = 'site_settings') then
    raise exception 'شغّل 01-hardening.sql الأول (أو 00-all-in-one.sql).';
  end if;
  if not exists (select 1 from information_schema.routines
                 where routine_schema = 'public' and routine_name = 'is_admin') then
    raise exception 'دالة is_admin مش موجودة: شغّل 01-hardening.sql الأول.';
  end if;
end $$;

-- ------------------------------------------------------------
-- 1) نصوص وصور وروابط الصفحات
--    كل صف = عنصر واحد في الصفحة. kind:
--      text     سطر قصير
--      longtext فقرة أو أكتر
--      html     نص منسق (بيتنضف قبل العرض)
--      image    صورة (value_ar = الرابط، text_ar = الوصف البديل)
--      link     رابط (value_ar = العنوان، text_ar = النص الظاهر)
-- ------------------------------------------------------------
create table if not exists public.site_blocks (
  id         uuid primary key default gen_random_uuid(),
  page       text not null,
  key        text not null,
  label_ar   text not null default '',
  hint_ar    text not null default '',
  kind       text not null default 'text',
  value_ar   text not null default '',
  value_en   text not null default '',
  text_ar    text not null default '',
  sort_order integer not null default 0,
  visible    boolean not null default true,
  updated_at timestamptz not null default now(),
  constraint site_blocks_page_key_uniq unique (page, key),
  constraint site_blocks_kind_chk check (kind in ('text','longtext','html','image','link'))
);
create index if not exists site_blocks_page_idx on public.site_blocks (page, sort_order);

-- ------------------------------------------------------------
-- 2) أقسام الصفحة الرئيسية: الترتيب والإظهار
-- ------------------------------------------------------------
create table if not exists public.home_sections (
  key        text primary key,
  label_ar   text not null default '',
  sort_order integer not null default 0,
  visible    boolean not null default true,
  updated_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- 3) كروت الأقسام (الخدمات / مجالات العمل / كيف نبدأ)
-- ------------------------------------------------------------
create table if not exists public.home_items (
  id         uuid primary key default gen_random_uuid(),
  seed_key   text unique,
  grp        text not null,
  title_ar   text not null default '',
  desc_ar    text not null default '',
  icon       text not null default '',
  link       text not null default '',
  tag_ar     text not null default '',
  highlight  boolean not null default false,
  sort_order integer not null default 0,
  visible    boolean not null default true,
  updated_at timestamptz not null default now(),
  constraint home_items_grp_chk check (grp in ('services','areas','how'))
);
create index if not exists home_items_grp_idx on public.home_items (grp, sort_order);

-- ------------------------------------------------------------
-- 4) الأسئلة الشائعة
-- ------------------------------------------------------------
create table if not exists public.faqs (
  id          uuid primary key default gen_random_uuid(),
  seed_key    text unique,
  question_ar text not null default '',
  answer_ar   text not null default '',
  sort_order  integer not null default 0,
  visible     boolean not null default true,
  updated_at  timestamptz not null default now()
);

-- ------------------------------------------------------------
-- 5) آراء العملاء (فاضية في الأول: ما ينفعش نكتب رأي من عندنا)
-- ------------------------------------------------------------
create table if not exists public.testimonials (
  id         uuid primary key default gen_random_uuid(),
  name_ar    text not null default '',
  role_ar    text not null default '',
  quote_ar   text not null default '',
  image_url  text not null default '',
  sort_order integer not null default 0,
  visible    boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- 6) القوائم: العلوية والسفلية
-- ------------------------------------------------------------
create table if not exists public.menus (
  id         uuid primary key default gen_random_uuid(),
  seed_key   text unique,
  location   text not null default 'top',
  label_ar   text not null default '',
  url        text not null default '',
  sort_order integer not null default 0,
  visible    boolean not null default true,
  updated_at timestamptz not null default now(),
  constraint menus_location_chk check (location in ('top','footer'))
);
create index if not exists menus_loc_idx on public.menus (location, sort_order);

-- ------------------------------------------------------------
-- 7) صفحة المحامي: صف واحد
-- ------------------------------------------------------------
create table if not exists public.lawyer (
  id         integer primary key default 1 check (id = 1),
  name_ar    text not null default '',
  title_ar   text not null default '',
  bio_ar     text not null default '',
  photo_url  text not null default '',
  quals      text[] not null default '{}',
  experience text[] not null default '{}',
  stats      jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- 8) إعداد الريلز: الاسم والرقم والرابط في آخر كل ريل
-- ------------------------------------------------------------
create table if not exists public.reels_config (
  id       integer primary key default 1 check (id = 1),
  brand_ar text not null default '',
  whatsapp text not null default '',
  site_url text not null default '',
  logo_url text not null default '',
  enabled  boolean not null default true,
  updated_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- 9) أنواع الاستشارات وأسعارها
-- ------------------------------------------------------------
create table if not exists public.consult_types (
  id         uuid primary key default gen_random_uuid(),
  seed_key   text unique,
  label_ar   text not null default '',
  price_egp  integer,
  note_ar    text not null default '',
  sort_order integer not null default 0,
  visible    boolean not null default true,
  updated_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- 10) المواعيد المتاحة: ساعات أسبوعية + أيام مقفولة
-- ------------------------------------------------------------
create table if not exists public.availability_hours (
  id         uuid primary key default gen_random_uuid(),
  seed_key   text unique,
  weekday    integer not null check (weekday between 0 and 6),
  start_time time not null,
  end_time   time not null,
  visible    boolean not null default true,
  updated_at timestamptz not null default now(),
  constraint availability_hours_order_chk check (end_time > start_time)
);

create table if not exists public.availability_blocks (
  id         uuid primary key default gen_random_uuid(),
  day        date not null unique,
  reason_ar  text not null default '',
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- 11) الحجوزات: ملاحظات داخلية + تعليم "تم الاطلاع"
--     (البيانات اللي بيكتبها العميل ما تتغيرش)
-- ------------------------------------------------------------
alter table public.bookings add column if not exists internal_notes text not null default '';
alter table public.bookings add column if not exists admin_seen_at timestamptz;

create or replace function public.bookings_guard_update()
returns trigger language plpgsql as $$
begin
  if new.name is distinct from old.name or new.phone is distinct from old.phone
     or new.service is distinct from old.service or new.day is distinct from old.day
     or new.slot is distinct from old.slot or new.notes is distinct from old.notes
     or new.created_at is distinct from old.created_at or new.id is distinct from old.id then
    raise exception 'مسموح بتغيير الحالة والملاحظات الداخلية فقط';
  end if;
  new.updated_at := now();
  return new;
end $$;

-- ------------------------------------------------------------
-- 12) updated_at تلقائي
-- ------------------------------------------------------------
drop trigger if exists site_blocks_touch on public.site_blocks;
create trigger site_blocks_touch before update on public.site_blocks
  for each row execute function public.touch_updated_at();
drop trigger if exists home_sections_touch on public.home_sections;
create trigger home_sections_touch before update on public.home_sections
  for each row execute function public.touch_updated_at();
drop trigger if exists home_items_touch on public.home_items;
create trigger home_items_touch before update on public.home_items
  for each row execute function public.touch_updated_at();
drop trigger if exists faqs_touch on public.faqs;
create trigger faqs_touch before update on public.faqs
  for each row execute function public.touch_updated_at();
drop trigger if exists testimonials_touch on public.testimonials;
create trigger testimonials_touch before update on public.testimonials
  for each row execute function public.touch_updated_at();
drop trigger if exists menus_touch on public.menus;
create trigger menus_touch before update on public.menus
  for each row execute function public.touch_updated_at();
drop trigger if exists lawyer_touch on public.lawyer;
create trigger lawyer_touch before update on public.lawyer
  for each row execute function public.touch_updated_at();
drop trigger if exists reels_touch on public.reels_config;
create trigger reels_touch before update on public.reels_config
  for each row execute function public.touch_updated_at();
drop trigger if exists consult_types_touch on public.consult_types;
create trigger consult_types_touch before update on public.consult_types
  for each row execute function public.touch_updated_at();
drop trigger if exists availability_hours_touch on public.availability_hours;
create trigger availability_hours_touch before update on public.availability_hours
  for each row execute function public.touch_updated_at();

-- ------------------------------------------------------------
-- 13) الأمان: قراءة عامة للمنشور بس، وكتابة للأدمن بس
-- ------------------------------------------------------------
alter table public.site_blocks        enable row level security;
alter table public.home_sections      enable row level security;
alter table public.home_items         enable row level security;
alter table public.faqs               enable row level security;
alter table public.testimonials       enable row level security;
alter table public.menus              enable row level security;
alter table public.lawyer             enable row level security;
alter table public.reels_config       enable row level security;
alter table public.consult_types      enable row level security;
alter table public.availability_hours enable row level security;
alter table public.availability_blocks enable row level security;

revoke all on public.site_blocks, public.home_sections, public.home_items, public.faqs,
             public.testimonials, public.menus, public.lawyer, public.reels_config,
             public.consult_types, public.availability_hours, public.availability_blocks
  from anon, authenticated;

grant select on public.site_blocks, public.home_sections, public.home_items, public.faqs,
                public.testimonials, public.menus, public.lawyer, public.reels_config,
                public.consult_types, public.availability_hours, public.availability_blocks
  to anon, authenticated;
grant insert, update, delete on public.site_blocks, public.home_sections, public.home_items,
      public.faqs, public.testimonials, public.menus, public.lawyer, public.reels_config,
      public.consult_types, public.availability_hours, public.availability_blocks
  to authenticated;

do $$
declare t text;
begin
  foreach t in array array['site_blocks','home_sections','home_items','faqs','testimonials',
                           'menus','lawyer','reels_config','consult_types','availability_hours',
                           'availability_blocks']
  loop
    execute format('drop policy if exists %I_public_read on public.%I', t, t);
    execute format('drop policy if exists %I_admin_all on public.%I', t, t);
  end loop;
end $$;

-- قراءة الزوار: المحتوى الظاهر بس (الإخفاء بيتم في الجدول نفسه)
create policy site_blocks_public_read on public.site_blocks
  for select to anon using (visible);
create policy home_sections_public_read on public.home_sections
  for select to anon using (true);
create policy home_items_public_read on public.home_items
  for select to anon using (visible);
create policy faqs_public_read on public.faqs
  for select to anon using (visible);
create policy testimonials_public_read on public.testimonials
  for select to anon using (visible);
create policy menus_public_read on public.menus
  for select to anon using (visible);
create policy lawyer_public_read on public.lawyer
  for select to anon using (true);
create policy reels_config_public_read on public.reels_config
  for select to anon using (true);
create policy consult_types_public_read on public.consult_types
  for select to anon using (visible);
create policy availability_hours_public_read on public.availability_hours
  for select to anon using (visible);
create policy availability_blocks_public_read on public.availability_blocks
  for select to anon using (true);

-- الأدمن: كل حاجة
create policy site_blocks_admin_all on public.site_blocks
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy home_sections_admin_all on public.home_sections
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy home_items_admin_all on public.home_items
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy faqs_admin_all on public.faqs
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy testimonials_admin_all on public.testimonials
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy menus_admin_all on public.menus
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy lawyer_admin_all on public.lawyer
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy reels_config_admin_all on public.reels_config
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy consult_types_admin_all on public.consult_types
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy availability_hours_admin_all on public.availability_hours
  for all to authenticated using (public.is_admin()) with check (public.is_admin());
create policy availability_blocks_admin_all on public.availability_blocks
  for all to authenticated using (public.is_admin()) with check (public.is_admin());

-- ------------------------------------------------------------
-- 14) صندوق صور اللوحة (رفع الصور من المتصفح)
-- ------------------------------------------------------------
do $$
begin
  insert into storage.buckets (id, name, public) values ('media', 'media', true)
    on conflict (id) do nothing;
exception when others then
  raise notice 'ما قدرناش ننشئ bucket media تلقائيًا (%). اعمله يدويًا من Storage باسم media وpublic.', sqlerrm;
end $$;

do $$
begin
  execute 'drop policy if exists media_public_read on storage.objects';
  execute 'create policy media_public_read on storage.objects for select to anon, authenticated using (bucket_id = ''media'')';
  execute 'drop policy if exists media_admin_insert on storage.objects';
  execute 'create policy media_admin_insert on storage.objects for insert to authenticated with check (bucket_id = ''media'' and public.is_admin())';
  execute 'drop policy if exists media_admin_update on storage.objects';
  execute 'create policy media_admin_update on storage.objects for update to authenticated using (bucket_id = ''media'' and public.is_admin())';
  execute 'drop policy if exists media_admin_delete on storage.objects';
  execute 'create policy media_admin_delete on storage.objects for delete to authenticated using (bucket_id = ''media'' and public.is_admin())';
exception when others then
  raise notice 'سياسات التخزين اتعملت جزئيًا (%): راجع Storage → media.', sqlerrm;
end $$;

-- ------------------------------------------------------------
-- 15) دالة واحدة بترجّع كل المحتوى العام للصفحات
--     (الصفحات بتستدعيها مرة واحدة عند التحميل)
-- ------------------------------------------------------------
create or replace function public.public_content()
returns jsonb
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select jsonb_build_object(
    'v', 1,
    'settings', coalesce((
      select jsonb_object_agg(key, jsonb_build_object('ar', value_ar, 'en', value_en))
      from public.site_settings where is_public), '{}'::jsonb),
    'blocks', coalesce((
      select jsonb_object_agg(key, jsonb_build_object('kind', kind, 'ar', value_ar,
                                                      'en', value_en, 'text', text_ar))
      from public.site_blocks where visible), '{}'::jsonb),
    'sections', coalesce((
      select jsonb_agg(jsonb_build_object('key', key, 'order', sort_order, 'visible', visible)
                       order by sort_order)
      from public.home_sections), '[]'::jsonb),
    'items', coalesce((
      select jsonb_agg(jsonb_build_object('id', id, 'grp', grp, 'title', title_ar, 'desc', desc_ar,
                                          'icon', icon, 'link', link, 'tag', tag_ar,
                                          'highlight', highlight, 'order', sort_order)
                       order by sort_order)
      from public.home_items where visible), '[]'::jsonb),
    'faqs', coalesce((
      select jsonb_agg(jsonb_build_object('id', id, 'q', question_ar, 'a', answer_ar, 'order', sort_order)
                       order by sort_order)
      from public.faqs where visible), '[]'::jsonb),
    'testimonials', coalesce((
      select jsonb_agg(jsonb_build_object('id', id, 'name', name_ar, 'role', role_ar,
                                          'quote', quote_ar, 'image', image_url, 'order', sort_order)
                       order by sort_order)
      from public.testimonials where visible), '[]'::jsonb),
    'menus', coalesce((
      select jsonb_object_agg(loc, links) from (
        select location as loc,
               jsonb_agg(jsonb_build_object('label', label_ar, 'url', url, 'order', sort_order)
                         order by sort_order) as links
        from public.menus where visible group by location) m), '{}'::jsonb),
    'lawyer', coalesce((select to_jsonb(l) - 'updated_at' from public.lawyer l where id = 1), '{}'::jsonb),
    'reels', coalesce((select to_jsonb(r) - 'updated_at' from public.reels_config r where id = 1), '{}'::jsonb),
    'consult_types', coalesce((
      select jsonb_agg(jsonb_build_object('id', id, 'label', label_ar, 'price', price_egp,
                                          'note', note_ar, 'order', sort_order)
                       order by sort_order)
      from public.consult_types where visible), '[]'::jsonb),
    'hours', coalesce((
      select jsonb_agg(jsonb_build_object('weekday', weekday, 'from', start_time, 'to', end_time)
                       order by weekday, start_time)
      from public.availability_hours where visible), '[]'::jsonb),
    'blocked_days', coalesce((
      select jsonb_agg(day order by day) from public.availability_blocks), '[]'::jsonb)
  );
$$;
revoke all on function public.public_content() from public;
grant execute on function public.public_content() to anon, authenticated;

-- ------------------------------------------------------------
-- 16) القيم الابتدائية (بتتضاف مرة واحدة، وما بتكتبش فوق تعديلاتك)
-- ------------------------------------------------------------
insert into public.lawyer (id) values (1) on conflict (id) do nothing;
insert into public.reels_config (id) values (1) on conflict (id) do nothing;

