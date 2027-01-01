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

insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.hero.badge$md$,$md$سطر التعريف فوق الاسم$md$,$md$$md$,$md$text$md$,$md$محمود هشام · محامٍ مصري ومؤسس مِداد$md$,$md$$md$,$md$$md$,0)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.hero.photo$md$,$md$صورة الهيرو$md$,$md$$md$,$md$image$md$,$md$/assets/mahmoud-hesham-300.webp$md$,$md$محمود هشام، مؤسس مِداد$md$,$md$$md$,1)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.hero.kick$md$,$md$الكلمة الصغيرة فوق العنوان$md$,$md$$md$,$md$text$md$,$md$MEDAD$md$,$md$$md$,$md$$md$,2)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.hero.title$md$,$md$العنوان الرئيسي$md$,$md$$md$,$md$text$md$,$md$مِداد للمحاماة$md$,$md$$md$,$md$$md$,3)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.hero.sub$md$,$md$الجملة تحت العنوان$md$,$md$$md$,$md$text$md$,$md$حلول قانونية مدروسة. وتمثيل قانوني مسؤول.$md$,$md$$md$,$md$$md$,4)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.hero.desc$md$,$md$الوصف تحت الجملة$md$,$md$$md$,$md$longtext$md$,$md$التقاضي والتمثيل أمام المحاكم، والجرائم الإلكترونية، والعقود، والاستشارات، في جميع فروع القانون المصري.$md$,$md$$md$,$md$$md$,5)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.hero.btn1$md$,$md$زر «اطلب استشارة»$md$,$md$$md$,$md$link$md$,$md$./contact/$md$,$md$اطلب استشارة$md$,$md$$md$,6)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.hero.btn2$md$,$md$زر «تعرّف على المؤسس»$md$,$md$$md$,$md$link$md$,$md$./founder/$md$,$md$تعرّف على المؤسس$md$,$md$$md$,7)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.services.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$SERVICES$md$,$md$$md$,$md$$md$,8)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.services.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$الخدمات القانونية$md$,$md$$md$,$md$$md$,9)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.services.cta$md$,$md$زر أسفل الخدمات$md$,$md$$md$,$md$link$md$,$md$./book/$md$,$md$اطلب استشارة أونلاين$md$,$md$$md$,10)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.services.more$md$,$md$رابط «المجالات التفصيلية»$md$,$md$$md$,$md$link$md$,$md$./legal/$md$,$md$المجالات التفصيلية ←$md$,$md$$md$,11)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.areas.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$PRACTICE AREAS$md$,$md$$md$,$md$$md$,12)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.areas.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$مجالات العمل$md$,$md$$md$,$md$$md$,13)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.areas.more$md$,$md$رابط «كل المجالات»$md$,$md$$md$,$md$link$md$,$md$./#areas$md$,$md$كل المجالات ←$md$,$md$$md$,14)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.areas.scope$md$,$md$سطر النطاق الجغرافي$md$,$md$$md$,$md$longtext$md$,$md$نستقبل الطلبات من كل محافظات مصر، وتتوقف إمكانية تنفيذ كل خدمة على طبيعة العمل والجهة المختصة.$md$,$md$$md$,$md$$md$,15)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.how.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$HOW IT WORKS$md$,$md$$md$,$md$$md$,16)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.how.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$كيف نبدأ$md$,$md$$md$,$md$$md$,17)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.youtube.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$YOUTUBE$md$,$md$$md$,$md$$md$,18)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.youtube.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$فيديوهات مِداد على يوتيوب$md$,$md$$md$,$md$$md$,19)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.youtube.lead$md$,$md$الجملة التعريفية$md$,$md$$md$,$md$text$md$,$md$شروحات قانونية مبسطة على قناة مِداد.$md$,$md$$md$,$md$$md$,20)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.youtube.btn1$md$,$md$زر القناة$md$,$md$$md$,$md$link$md$,$md$https://www.youtube.com/@medadlegal$md$,$md$قناتنا على يوتيوب$md$,$md$$md$,21)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.youtube.btn2$md$,$md$زر صفحة الفيديوهات$md$,$md$$md$,$md$link$md$,$md$./videos/$md$,$md$صفحة الفيديوهات$md$,$md$$md$,22)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.founder.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$FOUNDER$md$,$md$$md$,$md$$md$,23)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.founder.title$md$,$md$اسم المؤسس$md$,$md$$md$,$md$text$md$,$md$محمود هشام محمود أبو الفضل$md$,$md$$md$,$md$$md$,24)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.founder.lead$md$,$md$نبذة المؤسس$md$,$md$$md$,$md$longtext$md$,$md$محامٍ مصري ومؤسس مِداد. يهتم بالقانون والتشريعات والعقود ومجالات الأعمال والتكنولوجيا والذكاء الاصطناعي. يقوم مِداد على أن المعرفة القانونية يجب أن تكون عملية، وأن الممارسة القانونية تنمو بالمسؤولية والتعلّم المستمر.$md$,$md$$md$,$md$$md$,25)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.founder.photo$md$,$md$صورة المؤسس$md$,$md$$md$,$md$image$md$,$md$/assets/mahmoud-hesham-300.webp$md$,$md$محمود هشام، مؤسس مِداد$md$,$md$$md$,26)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.founder.btn$md$,$md$زر صفحة المؤسس$md$,$md$$md$,$md$link$md$,$md$./founder/$md$,$md$تعرّف على المؤسس$md$,$md$$md$,27)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.partnership.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$PARTNERSHIP$md$,$md$$md$,$md$$md$,28)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.partnership.title$md$,$md$عنوان الشراكة$md$,$md$$md$,$md$text$md$,$md$شراكة مِداد مع مكتب الأستاذ أحمد خلاف$md$,$md$$md$,$md$$md$,29)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.partnership.name$md$,$md$اسم الشريك$md$,$md$$md$,$md$text$md$,$md$الأستاذ أحمد خلاف$md$,$md$$md$,$md$$md$,30)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.partnership.role$md$,$md$صفة الشريك$md$,$md$$md$,$md$text$md$,$md$محامٍ بالنقض، أكثر من 20 سنة خبرة في المحاماة$md$,$md$$md$,$md$$md$,31)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.partnership.photo$md$,$md$صورة الشريك$md$,$md$$md$,$md$image$md$,$md$data:image/jpeg;base64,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$md$,$md$الأستاذ أحمد خلاف$md$,$md$$md$,32)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.partnership.quote$md$,$md$جملة عن الشراكة$md$,$md$$md$,$md$longtext$md$,$md$التمثيل القضائي برئاسة الأستاذ أحمد خلاف، لخبرته الطويلة$md$,$md$$md$,$md$$md$,33)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.partnership.btn1$md$,$md$زر أول$md$,$md$$md$,$md$link$md$,$md$./partnership/$md$,$md$التعاون$md$,$md$$md$,34)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.partnership.btn2$md$,$md$زر ثاني$md$,$md$$md$,$md$link$md$,$md$./founder/$md$,$md$تعرّف على المؤسس$md$,$md$$md$,35)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.faq.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$FAQ$md$,$md$$md$,$md$$md$,36)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.faq.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$أسئلة شائعة$md$,$md$$md$,$md$$md$,37)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.consult.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$CONSULTATION$md$,$md$$md$,$md$$md$,38)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.consult.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$اطلب استشارة$md$,$md$$md$,$md$$md$,39)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.consult.box_title$md$,$md$عنوان الصندوق$md$,$md$$md$,$md$text$md$,$md$طلب استشارة أو تواصل عام$md$,$md$$md$,$md$$md$,40)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.consult.box_text$md$,$md$نص الصندوق$md$,$md$$md$,$md$longtext$md$,$md$اكتب تفاصيل موقفك أو رسالتك وسنرد عليك عبر واتساب.$md$,$md$$md$,$md$$md$,41)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.articles.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$LEGAL INSIGHTS$md$,$md$$md$,$md$$md$,42)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.articles.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$أحدث المقالات القانونية$md$,$md$$md$,$md$$md$,43)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.knowledge.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$KNOWLEDGE RESOURCES$md$,$md$$md$,$md$$md$,44)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.knowledge.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$مصادر المعرفة$md$,$md$$md$,$md$$md$,45)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.knowledge.lead$md$,$md$الجملة التعريفية$md$,$md$$md$,$md$text$md$,$md$مقالات وأبحاث، ومكتبة رقمية بملفات PDF للتحميل.$md$,$md$$md$,$md$$md$,46)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.about.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$عن مِداد$md$,$md$$md$,$md$$md$,47)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.about.lead$md$,$md$نص «عن مِداد»$md$,$md$$md$,$md$longtext$md$,$md$مِداد للمحاماة، مكتب محاماة بالشراكة مع مكتب الأستاذ أحمد خلاف، محامٍ بالنقض. يقوم على المعرفة القانونية والبحث والدراسة العملية والمسؤولية المهنية، ويهدف إلى بناء ممارسة قانونية ذات هوية واضحة تنمو تدريجيًا داخل مصر، مع إمكانية امتداد مهني دولي مستقبلًا وفقًا للقوانين والاتفاقيات المنظمة.$md$,$md$$md$,$md$$md$,48)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.about.more$md$,$md$رابط «اقرأ المزيد»$md$,$md$$md$,$md$link$md$,$md$./about/$md$,$md$اقرأ المزيد ←$md$,$md$$md$,49)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.contact.eyebrow$md$,$md$عنوان القسم الصغير$md$,$md$$md$,$md$text$md$,$md$CONTACT$md$,$md$$md$,$md$$md$,50)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$home.contact.title$md$,$md$عنوان القسم$md$,$md$$md$,$md$text$md$,$md$تواصل$md$,$md$$md$,$md$$md$,51)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$footer.tagline$md$,$md$سطر تحت الشعار في الفوتر$md$,$md$$md$,$md$text$md$,$md$مِداد للمحاماة$md$,$md$$md$,$md$$md$,52)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$home$md$,$md$footer.trust$md$,$md$سطر الثقة أسفل الفوتر$md$,$md$$md$,$md$longtext$md$,$md$المحتوى مبني على القانون المصري · الرد على الاستفسارات خلال يوم عمل واحد · المسؤول عن المحتوى: محمود هشام محمود أبو الفضل. المحتوى هنا للتعريف العام ولا يُعد استشارة قانونية، ولا ينشئ علاقة بين محامٍ وموكل قبل الاتفاق على ذلك صراحة.$md$,$md$$md$,$md$$md$,53)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.name$md$,$md$الاسم الظاهر$md$,$md$$md$,$md$text$md$,$md$المحامي محمود هشام$md$,$md$$md$,$md$$md$,54)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.role$md$,$md$الصفة$md$,$md$$md$,$md$text$md$,$md$محامٍ مصري · مؤسس مِداد للمحاماة$md$,$md$$md$,$md$$md$,55)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.photo$md$,$md$الصورة الشخصية$md$,$md$$md$,$md$image$md$,$md$/assets/mahmoud-hesham-300.webp$md$,$md$المحامي محمود هشام — صورة شخصية$md$,$md$$md$,56)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.bio1$md$,$md$النبذة — الفقرة الأولى$md$,$md$$md$,$md$longtext$md$,$md$محمود هشام محامٍ مصري، ومؤسس مِداد للمحاماة. ليسانس الحقوق، جامعة سوهاج. بدأ من دراسة القانون، ثم عمل على ملفات القانون المدني والتجاري والعقود.$md$,$md$$md$,$md$$md$,57)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.bio2$md$,$md$النبذة — الفقرة الثانية$md$,$md$$md$,$md$longtext$md$,$md$يعمل حاليًا مع مكتب الأستاذ أحمد خلاف، المحامي بالنقض، على ملفات العملاء من قراءة الأوراق إلى الجلسات.$md$,$md$$md$,$md$$md$,58)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.bio3$md$,$md$النبذة — الفقرة الثالثة$md$,$md$$md$,$md$longtext$md$,$md$قامت فكرة مِداد على ملاحظة بسيطة: كثير من الناس يتأخرون في الخطوة القانونية الصحيحة لأنهم لا يفهمون ما يحدث ولا ما سيأتي. لذلك يقوم عمل المكتب على شرح واضح للخطوة الأولى، وتوثيق كل مرحلة، ورد مفهوم على الأسئلة قبل أن تتحول إلى خلاف.$md$,$md$$md$,$md$$md$,59)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.interests$md$,$md$الاهتمامات$md$,$md$كل اهتمام في سطر$md$,$md$longtext$md$,$md$العقود
القانون المدني
الجرائم الإلكترونية
القضايا العقارية
الشيكات
المستندات الموقّعة على بياض
أدلة المحادثات الرقمية$md$,$md$$md$,$md$$md$,60)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.cta_btn$md$,$md$زر دعوة التواصل$md$,$md$$md$,$md$link$md$,$md$https://wa.me/201035718878?text=%D8%A7%D9%84%D8%B3%D9%84%D8%A7%D9%85%20%D8%B9%D9%84%D9%8A%D9%83%D9%85%D8%8C%20%D8%A3%D8%B1%D8%BA%D8%A8%20%D9%81%D9%8A%20%D8%A7%D8%B3%D8%AA%D8%B4%D8%A7%D8%B1%D8%A9%20%D9%82%D8%A7%D9%86%D9%88%D9%86%D9%8A%D8%A9%20%D8%B9%D8%A8%D8%B1%20%D9%85%D9%90%D8%AF%D8%A7%D8%AF%20%D9%84%D9%84%D9%85%D8%AD%D8%A7%D9%85%D8%A7%D8%A9.$md$,$md$اطلب استشارة$md$,$md$$md$,61)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.cta_text$md$,$md$نص دعوة التواصل$md$,$md$$md$,$md$longtext$md$,$md$لو موقفك محتاج توضيحًا قانونيًا، اكتب لنا ملخصًا قصيرًا على واتساب، ونوضّح لك الخطوة التالية ومواعيدها.$md$,$md$$md$,$md$$md$,62)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.foot_contact$md$,$md$بيانات الاتصال أسفل الصفحة$md$,$md$$md$,$md$longtext$md$,$md$محمود هشام محمود أبو الفضل
ش الثورة، طهطا، سوهاج$md$,$md$$md$,$md$$md$,63)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$founder$md$,$md$founder.disclaimer$md$,$md$تنويه أسفل الصفحة$md$,$md$$md$,$md$longtext$md$,$md$المحتوى هنا للتعريف العام ولا يُعد استشارة قانونية، ولا ينشئ علاقة بين محامٍ وموكل قبل الاتفاق على ذلك صراحة. مِداد للمحاماة © 2026 — جميع الحقوق محفوظة.$md$,$md$$md$,$md$$md$,64)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$book$md$,$md$book.title$md$,$md$عنوان الصفحة$md$,$md$$md$,$md$text$md$,$md$اطلب استشارة أونلاين$md$,$md$$md$,$md$$md$,65)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$book$md$,$md$book.intro$md$,$md$الجملة تحت العنوان$md$,$md$$md$,$md$longtext$md$,$md$اختر الخدمة واليوم والساعة المناسبين لك، وسنؤكد الموعد معك عبر واتساب.$md$,$md$$md$,$md$$md$,66)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$book$md$,$md$book.note$md$,$md$ملاحظة أسفل النموذج$md$,$md$$md$,$md$longtext$md$,$md$هذا طلب حجز، ولا يتأكد الموعد إلا بعد تأكيد المكتب معك. نحفظ الاسم والموبايل وتفاصيل الطلب لنتواصل معك فقط. من فضلك لا تكتب معلومات سرية أو مستندات هنا.$md$,$md$$md$,$md$$md$,67)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ($md$book$md$,$md$book.disclaimer$md$,$md$تنويه أسفل الصفحة$md$,$md$$md$,$md$longtext$md$,$md$المحتوى هنا للتعريف العام ولا يُعد استشارة قانونية، ولا ينشئ علاقة بين محامٍ وموكل قبل الاتفاق على ذلك صراحة. مِداد للمحاماة © 2026 — جميع الحقوق محفوظة.$md$,$md$$md$,$md$$md$,68)
on conflict (page,key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$hero$md$,$md$الهيرو (أول الشاشة)$md$,0,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$services$md$,$md$الخدمات القانونية$md$,10,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$areas$md$,$md$مجالات العمل$md$,20,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$how$md$,$md$كيف نبدأ$md$,30,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$youtube$md$,$md$فيديوهات يوتيوب$md$,40,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$founder$md$,$md$المؤسس (مختصر الرئيسية)$md$,50,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$partnership$md$,$md$الشراكة$md$,60,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$faq$md$,$md$الأسئلة الشائعة$md$,70,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$consult$md$,$md$اطلب استشارة$md$,80,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$articles$md$,$md$أحدث المقالات$md$,90,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$knowledge$md$,$md$مصادر المعرفة$md$,100,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$about$md$,$md$عن مِداد$md$,110,true)
on conflict (key) do nothing;
insert into public.home_sections(key,label_ar,sort_order,visible)
values ($md$contact$md$,$md$تواصل$md$,120,true)
on conflict (key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$services-1$md$,$md$services$md$,$md$استشارة قانونية أونلاين$md$,$md$اشرح موقفك، ونراجعه، ونحدد معك الخطوة التالية.$md$,$md$<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 8.5 8.5 0 0 1-3.8-.9L3 21l1.9-5.1A8.4 8.4 0 0 1 12 3a8.4 8.4 0 0 1 9 8.5z"></path></svg>$md$,$md$./book/$md$,$md$الأولوية$md$,true,10,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$services-2$md$,$md$services$md$,$md$التقاضي والتمثيل أمام المحاكم$md$,$md$رفع الدعاوى والدفاع فيها، وحضور الجلسات، ومتابعة القضية حتى الحكم وتنفيذه.$md$,$md$<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M12 3v18M7 21h10M5 7h14M8 7l-3 7h6zM16 7l-3 7h6z"></path></svg>$md$,$md$./legal/litigation/$md$,$md$$md$,false,20,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$services-3$md$,$md$services$md$,$md$صياغة ومراجعة العقود$md$,$md$صياغة العقود والاتفاقيات ومراجعتها قبل التوقيع.$md$,$md$<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><path d="M14 2v6h6M8 13h8M8 17h5"></path></svg>$md$,$md$./legal/contracts/$md$,$md$$md$,false,30,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$services-4$md$,$md$services$md$,$md$التوكيلات والإجراءات$md$,$md$إعداد التوكيلات ومتابعة الإجراءات أمام الجهات المختصة.$md$,$md$<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M9 11l3 3L22 4"></path><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"></path></svg>$md$,$md$./contact/$md$,$md$$md$,false,40,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$services-5$md$,$md$services$md$,$md$تأسيس الشركات$md$,$md$تأسيس الشركة واختيار شكلها القانوني وعقودها وإجراءاتها.$md$,$md$<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M3 21h18M5 21V7l8-4v18M19 21V11l-6-4M9 9h2M9 13h2M9 17h2"></path></svg>$md$,$md$./legal/company-formation/$md$,$md$$md$,false,50,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$services-6$md$,$md$services$md$,$md$التحكيم$md$,$md$شرط التحكيم وإجراءاته وحكمه وتنفيذه، والوساطة.$md$,$md$<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"></path></svg>$md$,$md$./legal/arbitration/$md$,$md$$md$,false,60,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$services-7$md$,$md$services$md$,$md$شؤون الأجانب$md$,$md$الإقامة والعمل والاستثمار والعقود لمن يقيم أو يعمل أو يستثمر في مصر من غير المصريين.$md$,$md$<svg aria-hidden="true" viewbox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"></path></svg>$md$,$md$./legal/foreigners/$md$,$md$$md$,false,70,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$areas-1$md$,$md$areas$md$,$md$التقاضي وقضايا التنفيذ$md$,$md$يتناول رفع الدعاوى والدفاع فيها، والإجراءات أمام المحاكم، والطعون على الأحكام، وتنفيذها.$md$,$md$$md$,$md$./legal/litigation/$md$,$md$$md$,false,10,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$areas-2$md$,$md$areas$md$,$md$الجرائم الإلكترونية والمعلوماتية$md$,$md$الابتزاز الإلكتروني، والاختراق، والنصب الإلكتروني، والتشهير عبر الإنترنت، والهواتف المسروقة، ومتابعة البلاغات والتحقيق والمحاكمة.$md$,$md$$md$,$md$./legal/cybercrime/$md$,$md$$md$,false,20,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$areas-3$md$,$md$areas$md$,$md$القانون الجنائي$md$,$md$يتناول الجرائم والعقوبات وإجراءات التحقيق والمحاكمة وضمانات الدفاع.$md$,$md$$md$,$md$./legal/criminal/$md$,$md$$md$,false,30,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$areas-4$md$,$md$areas$md$,$md$القانون المدني$md$,$md$يتناول العلاقات القانونية بين الأفراد والكيانات، مثل العقود والالتزامات والمسؤولية والتعويض وحقوق الملكية.$md$,$md$$md$,$md$./legal/civil/$md$,$md$$md$,false,40,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$areas-5$md$,$md$areas$md$,$md$قانون الأسرة والأحوال الشخصية$md$,$md$يتناول مسائل الزواج والطلاق والنفقة والحضانة والنسب والميراث وغيرها من شؤون الأسرة.$md$,$md$$md$,$md$./legal/family/$md$,$md$$md$,false,50,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$areas-6$md$,$md$areas$md$,$md$قانون الشركات والتجارة$md$,$md$يتناول تأسيس الشركات وعقودها وحوكمتها والأعمال التجارية والمنازعات التجارية.$md$,$md$$md$,$md$./legal/corporate/$md$,$md$$md$,false,60,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$how-1$md$,$md$how$md$,$md$اكتب لنا$md$,$md$اشرح موقفك باختصار عبر واتساب.$md$,$md$$md$,$md$$md$,$md$$md$,false,10,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$how-2$md$,$md$how$md$,$md$نراجع ونرد$md$,$md$نراجع ما كتبته ونرد عليك بالخطوة المناسبة.$md$,$md$$md$,$md$$md$,$md$$md$,false,20,true)
on conflict (seed_key) do nothing;
insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)
values ($md$how-3$md$,$md$how$md$,$md$نتفق صراحةً$md$,$md$لا تنشأ علاقة بين محامٍ وموكل إلا بعد اتفاق صريح.$md$,$md$$md$,$md$$md$,$md$$md$,false,30,true)
on conflict (seed_key) do nothing;
insert into public.faqs(seed_key,question_ar,answer_ar,sort_order,visible)
values ($md$faq-1$md$,$md$كيف أطلب استشارة؟$md$,$md$اكتب ملخص موقفك من نموذج التواصل أو على واتساب. تُفتح الرسالة في واتساب لتراجعها قبل الإرسال، ونرد عليك خلال يوم عمل واحد.$md$,10,true)
on conflict (seed_key) do nothing;
insert into public.faqs(seed_key,question_ar,answer_ar,sort_order,visible)
values ($md$faq-2$md$,$md$هل يمكن أن تكون الاستشارة عن بُعد؟$md$,$md$نعم، تُقدَّم الاستشارة عبر واتساب أو مكالمة هاتفية بحسب ما يناسبك.$md$,20,true)
on conflict (seed_key) do nothing;
insert into public.faqs(seed_key,question_ar,answer_ar,sort_order,visible)
values ($md$faq-3$md$,$md$ما المستندات التي أحتاجها؟$md$,$md$يختلف ذلك بحسب نوع الموقف: العقود والأوراق والمحادثات ذات الصلة. لا ترسل مستندات أو معلومات سرية قبل قبول الملف والاتفاق صراحةً على التعامل.$md$,30,true)
on conflict (seed_key) do nothing;
insert into public.faqs(seed_key,question_ar,answer_ar,sort_order,visible)
values ($md$faq-4$md$,$md$كيف تُحدَّد قيمة الاستشارة؟$md$,$md$التواصل الأول مجاني. الاستشارة ٢٠٠ جنيه تليفون/واتساب أو ٣٠٠ جنيه في المكتب..$md$,40,true)
on conflict (seed_key) do nothing;
insert into public.faqs(seed_key,question_ar,answer_ar,sort_order,visible)
values ($md$faq-5$md$,$md$هل يمكن تغيير الموعد أو إلغاؤه؟$md$,$md$يمكن طلب تغيير الموعد أو إلغائه عبر واتساب. تُتفق تفاصيل ذلك مع المكتب قبل بدء العمل.$md$,50,true)
on conflict (seed_key) do nothing;
insert into public.faqs(seed_key,question_ar,answer_ar,sort_order,visible)
values ($md$faq-6$md$,$md$هل تستقبلون طلبات من خارج سوهاج؟$md$,$md$نستقبل الطلبات من كل محافظات مصر، وتتوقف إمكانية تنفيذ كل خدمة على طبيعة العمل والجهة المختصة.$md$,60,true)
on conflict (seed_key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$site_name$md$,$md$مِداد للمحاماة$md$,$md$MEDAD Legal$md$,true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$brand_short$md$,$md$مِداد$md$,$md$MEDAD$md$,true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$logo_url$md$,$md$/assets/medad-mark.svg$md$,$md$/assets/medad-mark.svg$md$,true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$color_primary$md$,$md$#321923$md$,$md$#321923$md$,true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$color_accent$md$,$md$#B18A55$md$,$md$#B18A55$md$,true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$hours_note$md$,$md$السبت–الخميس 10 ص–6 م · الجمعة 5–10 م$md$,$md$Sat–Thu 10am–6pm · Fri 5–10pm$md$,true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$seo_title$md$,$md$مِداد للمحاماة | استشارات قانونية وتقاضٍ في مصر$md$,$md$مِداد للمحاماة | استشارات قانونية وتقاضٍ في مصر$md$,true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$seo_description$md$,$md$مكتب مِداد للمحاماة: استشارات قانونية، وصياغة ومراجعة العقود، وتجهيز الملفات والترافع أمام المحاكم المصرية، بلغة واضحة وخطوات محددة، من أول ورقة حتى الجلسة.$md$,$md$مكتب مِداد للمحاماة: استشارات قانونية، وصياغة ومراجعة العقود، وتجهيز الملفات والترافع أمام المحاكم المصرية، بلغة واضحة وخطوات محددة، من أول ورقة حتى الجلسة.$md$,true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ($md$whatsapp_greeting$md$,$md$السلام عليكم، أرغب في حجز استشارة عبر مِداد للمحاماة.$md$,$md$$md$,true)
on conflict (key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$top-1$md$,$md$top$md$,$md$الرئيسية$md$,$md$/$md$,10,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$top-2$md$,$md$top$md$,$md$مجالات العمل$md$,$md$/legal/$md$,20,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$top-3$md$,$md$top$md$,$md$المقالات$md$,$md$/articles/$md$,30,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$top-4$md$,$md$top$md$,$md$الفيديوهات$md$,$md$/videos/$md$,40,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$top-5$md$,$md$top$md$,$md$عن مِداد$md$,$md$/about/$md$,50,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$top-6$md$,$md$top$md$,$md$المؤسس$md$,$md$/founder/$md$,60,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$top-7$md$,$md$top$md$,$md$تواصل$md$,$md$/contact/$md$,70,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-1$md$,$md$footer$md$,$md$الرئيسية$md$,$md$./$md$,10,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-2$md$,$md$footer$md$,$md$مجالات العمل$md$,$md$./legal/$md$,20,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-3$md$,$md$footer$md$,$md$المقالات$md$,$md$./articles/$md$,30,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-4$md$,$md$footer$md$,$md$المؤسس$md$,$md$./founder/$md$,40,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-5$md$,$md$footer$md$,$md$الفيديوهات$md$,$md$./videos/$md$,50,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-6$md$,$md$footer$md$,$md$المكتبة$md$,$md$./library/$md$,60,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-7$md$,$md$footer$md$,$md$عن مِداد$md$,$md$./about/$md$,70,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-8$md$,$md$footer$md$,$md$تواصل$md$,$md$./contact/$md$,80,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-9$md$,$md$footer$md$,$md$الشراكة$md$,$md$./partnership/$md$,90,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-10$md$,$md$footer$md$,$md$الابتكار والمشروعات$md$,$md$./about/#projects$md$,100,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-11$md$,$md$footer$md$,$md$إشعار قانوني$md$,$md$./privacy.html$md$,110,true)
on conflict (seed_key) do nothing;
insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)
values ($md$footer-12$md$,$md$footer$md$,$md$سياسة الخصوصية$md$,$md$./privacy.html$md$,120,true)
on conflict (seed_key) do nothing;
insert into public.consult_types(seed_key,label_ar,price_egp,note_ar,sort_order,visible)
values ($md$consult-phone$md$,$md$بالتليفون أو واتساب$md$,200,$md$$md$,10,true)
on conflict (seed_key) do nothing;
insert into public.consult_types(seed_key,label_ar,price_egp,note_ar,sort_order,visible)
values ($md$consult-office$md$,$md$في المكتب$md$,300,$md$$md$,20,true)
on conflict (seed_key) do nothing;
insert into public.availability_hours(seed_key,weekday,start_time,end_time,visible)
values ($md$hours-fri$md$,5,$md$17:00$md$,$md$22:00$md$,true)
on conflict (seed_key) do nothing;
insert into public.availability_hours(seed_key,weekday,start_time,end_time,visible)
values ($md$hours-6$md$,6,$md$10:00$md$,$md$18:00$md$,true)
on conflict (seed_key) do nothing;
insert into public.availability_hours(seed_key,weekday,start_time,end_time,visible)
values ($md$hours-0$md$,0,$md$10:00$md$,$md$18:00$md$,true)
on conflict (seed_key) do nothing;
insert into public.availability_hours(seed_key,weekday,start_time,end_time,visible)
values ($md$hours-1$md$,1,$md$10:00$md$,$md$18:00$md$,true)
on conflict (seed_key) do nothing;
insert into public.availability_hours(seed_key,weekday,start_time,end_time,visible)
values ($md$hours-2$md$,2,$md$10:00$md$,$md$18:00$md$,true)
on conflict (seed_key) do nothing;
insert into public.availability_hours(seed_key,weekday,start_time,end_time,visible)
values ($md$hours-3$md$,3,$md$10:00$md$,$md$18:00$md$,true)
on conflict (seed_key) do nothing;
insert into public.availability_hours(seed_key,weekday,start_time,end_time,visible)
values ($md$hours-4$md$,4,$md$10:00$md$,$md$18:00$md$,true)
on conflict (seed_key) do nothing;
update public.lawyer set name_ar = coalesce(nullif(name_ar, ''), $md$محمود هشام محمود أبو الفضل$md$),
  title_ar = coalesce(nullif(title_ar, ''), $md$محامٍ مصري · مؤسس مِداد للمحاماة$md$),
  bio_ar = coalesce(nullif(bio_ar, ''), $md$محمود هشام محامٍ مصري، ومؤسس مِداد للمحاماة. ليسانس الحقوق، جامعة سوهاج. بدأ من دراسة القانون، ثم عمل على ملفات القانون المدني والتجاري والعقود.

يعمل حاليًا مع مكتب الأستاذ أحمد خلاف، المحامي بالنقض، على ملفات العملاء من قراءة الأوراق إلى الجلسات.$md$),
  photo_url = coalesce(nullif(photo_url, ''), $md$/assets/mahmoud-hesham-300.webp$md$),
  quals = case when quals = '{}' then $md${"ليسانس الحقوق، جامعة سوهاج"}$md$::text[] else quals end,
  experience = case when experience = '{}' then $md${"محامٍ يعمل مع مكتب الأستاذ أحمد خلاف"}$md$::text[] else experience end
where id = 1;
update public.reels_config set brand_ar = coalesce(nullif(brand_ar, ''), $md$مِداد للمحاماة$md$),
  whatsapp = coalesce(nullif(whatsapp, ''), $md$201035718878$md$),
  site_url = coalesce(nullif(site_url, ''), $md$https://medadlegal.github.io$md$),
  logo_url = coalesce(nullif(logo_url, ''), $md$/assets/medad-mark.svg$md$)
where id = 1;

commit;
