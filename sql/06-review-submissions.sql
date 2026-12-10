-- 06-review-submissions.sql — تقييمات الزوار: استقبال، مراجعة، نشر
-- 10 ديسمبر 2026
--
-- الغرض: الزائر يكتب تقييمه من صفحة «آراء العملاء» (اسم أو بدون اسم + تقييم
-- بالنجوم + نوع الخدمة اختياري + نص بحد أقصى 500 حرف). التقييم بيتسجل بحالة
-- «قيد المراجعة» وما بيظهرش للعامة غير بعد اعتماد المكتب من لوحة التحكم.
--
-- الأمان:
--   * مفيش أي صلاحية إدخال مباشرة للزائر على الجدول. الزائر بينادي دالة واحدة
--     بس، public.submit_review، وهي اللي بتكتب الصف وبتحدد الحالة بنفسها.
--   * الحالة (status) هي المصدر الوحيد للحقيقة: pending / published / rejected.
--     عمود visible بقى عمود محسوب من الحالة (status = 'published')، فمستحيل
--     يحصل تعارض بين الاتنين، والقراءة العامة لسه بتشترط visible.
--   * الزائر بيقرا المنشور بس. مفيش تحديث ولا حذف ولا قراءة للمخفي أو المرفوض.
--   * IP الزائر بيتخزن مقنّع (آخر جزء بيتشال) وبيتستخدم لمنع التكرار بس،
--     وما بيظهرش لأي زائر.
--
-- آمن: بيضيف أعمدة ودوال وإعدادات بس. ينفع يتنفّذ أكتر من مرة.
-- نفّذه مرة واحدة من Supabase → SQL Editor (بعد 04-cms.sql و 05-reviews.sql).

begin;

do $$
begin
  if not exists (select 1 from information_schema.tables
                 where table_schema = 'public' and table_name = 'testimonials') then
    raise exception 'شغّل 04-cms.sql الأول.';
  end if;
  if not exists (select 1 from information_schema.routines
                 where routine_schema = 'public' and routine_name = 'is_admin') then
    raise exception 'دالة is_admin مش موجودة: شغّل 01-hardening.sql الأول.';
  end if;
end $$;

-- ------------------------------------------------------------
-- 1) أعمدة الحالة والتمييز ونوع الخدمة والـ IP
-- ------------------------------------------------------------
alter table public.testimonials add column if not exists status text;
alter table public.testimonials add column if not exists featured boolean not null default false;
alter table public.testimonials add column if not exists service_ar text not null default '';
alter table public.testimonials add column if not exists ip_masked text not null default '';
alter table public.testimonials add column if not exists rating smallint;
alter table public.testimonials add column if not exists source_ar text not null default '';

-- الصفوف القديمة: اللي كان ظاهر يبقى منشور، واللي كان مخفي يبقى قيد المراجعة
update public.testimonials
   set status = case when coalesce(visible, true) then 'published' else 'pending' end
 where status is null;

alter table public.testimonials alter column status set default 'pending';
alter table public.testimonials alter column status set not null;

do $$
begin
  alter table public.testimonials
    add constraint testimonials_status_valid
    check (status in ('pending', 'published', 'rejected'));
exception
  when duplicate_object then null;
end $$;

do $$
begin
  alter table public.testimonials
    add constraint testimonials_rating_range
    check (rating is null or (rating between 1 and 5));
exception
  when duplicate_object then null;
end $$;

create index if not exists testimonials_status_idx
  on public.testimonials (status, created_at desc);

-- التقييم المنشور الموجود بالفعل (احمد حنفي) بيبقى مميز، عشان قسم الرئيسية
-- يفضل زي ما هو. الشرط على التاريخ بيخلي الملف آمن لو اتنفّذ تاني: ما بيميّزش
-- أي تقييم جديد اتضاف بعد كده، فما بيكتبش فوق اختيار المكتب.
update public.testimonials
   set featured = true
 where status = 'published'
   and featured = false
   and created_at < timestamptz '2026-12-10 12:00:00+00';

comment on column public.testimonials.status is
  'حالة التقييم: pending قيد المراجعة، published منشور، rejected مرفوض. هي المصدر الوحيد للحقيقة.';
comment on column public.testimonials.featured is
  'تقييم مميز: بيظهر في قسم آراء العملاء في الصفحة الرئيسية.';
comment on column public.testimonials.service_ar is
  'نوع الخدمة اللي اختاره صاحب التقييم من القايمة. اختياري.';
comment on column public.testimonials.ip_masked is
  'عنوان IP مقنّع (آخر جزء متشال) لمنع التكرار. ما بيظهرش لأي زائر.';

-- ------------------------------------------------------------
-- 2) visible يبقى عمود محسوب من الحالة
--    (بنشيل سياسة القراءة الأول لأن العمود تابع لها، ونعيد بناءها بعد كده)
-- ------------------------------------------------------------
drop policy if exists testimonials_public_read on public.testimonials;

alter table public.testimonials drop column if exists visible;
alter table public.testimonials
  add column visible boolean generated always as (status = 'published') stored;

create policy testimonials_public_read on public.testimonials
  for select to anon, authenticated using (status = 'published');

-- ------------------------------------------------------------
-- 3) إعادة بناء دالة المحتوى العام: التقييمات بقت بترجع التقييم والخدمة
--    والتمييز، ومرتبة بالامتياز الأول (عشان قسم الرئيسية ياخد المميز)
-- ------------------------------------------------------------
drop function if exists public.public_content();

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
                                          'quote', quote_ar, 'image', image_url, 'order', sort_order,
                                          'rating', rating, 'service', service_ar,
                                          'featured', featured, 'created', created_at)
                       order by featured desc, sort_order, created_at desc)
      from public.testimonials where status = 'published'), '[]'::jsonb),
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
-- 4) قسم «آراء العملاء» في الصفحة الرئيسية + نصوصه
-- ------------------------------------------------------------
insert into public.home_sections(key,label_ar,sort_order,visible)
values ('reviews', 'آراء العملاء', 65, true)
on conflict (key) do nothing;

insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ('home','home.reviews.eyebrow','السطر الصغير فوق عنوان الآراء','','text','REVIEWS','','REVIEWS',200)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ('home','home.reviews.title','عنوان قسم الآراء','','text','آراء عملائنا','','',201)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ('home','home.reviews.more','لينك «كل الآراء»','','link','./reviews/','كل الآراء ←','',202)
on conflict (page,key) do nothing;
insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)
values ('home','home.reviews.cta','زرار «اكتب تقييمك»','','link','./reviews/','اكتب تقييمك','',203)
on conflict (page,key) do nothing;

-- ------------------------------------------------------------
-- 5) إعدادات التقييمات
--    reviews_accept: استقبال تقييمات جديدة (on/off)
--    reviews_auto_publish: النشر التلقائي (off = مراجعة يدوية، وهو الافتراضي)
-- ------------------------------------------------------------
insert into public.site_settings(key,value_ar,value_en,is_public)
values ('reviews_accept','on','on',true)
on conflict (key) do nothing;
insert into public.site_settings(key,value_ar,value_en,is_public)
values ('reviews_auto_publish','off','off',false)
on conflict (key) do nothing;

-- ------------------------------------------------------------
-- 6) تنضيف النص قبل التخزين (منع حقن الأكواد)
--    بيشيل أي وسم HTML، وأي أقواس زاوية سايبة، والحروف المخفية (zero-width
--    واتجاه النص)، وحروف التحكم، وبيحوّل أي مسافات متكررة لمسافة واحدة.
-- ------------------------------------------------------------
create or replace function public.review_clean(p text)
returns text
language sql
immutable
as $fn$
  select btrim(
           regexp_replace(
             translate(
               regexp_replace(
                 regexp_replace(coalesce(p, ''), '<[^>]*>', ' ', 'g'),
                 '[<>]', '', 'g'),
               chr(8203) || chr(8204) || chr(8205) || chr(8206) || chr(8207)
               || chr(8234) || chr(8235) || chr(8236) || chr(8237) || chr(8238)
               || chr(8294) || chr(8295) || chr(8296) || chr(8297) || chr(65279),
               ''),
             '[[:cntrl:]]+', ' ', 'g'),
           ' ');
$fn$;

comment on function public.review_clean(text) is
  'تنضيف نص التقييم: بيشيل وسوم HTML والحروف المخفية وحروف التحكم وبيوحّد المسافات.';

-- ------------------------------------------------------------
-- 7) استقبال تقييم الزائر
--    الدالة هي اللي بتحدد الحالة، والزائر مش قادر يبعت حالة ولا visible.
-- ------------------------------------------------------------
drop function if exists public.submit_review(text, text, text, integer);

create or replace function public.submit_review(
  p_name    text,
  p_anon    boolean default false,
  p_service text default '',
  p_quote   text default '',
  p_rating  integer default null
) returns jsonb
language plpgsql
security definer
set search_path = public
as $fn$
declare
  v_name     text := public.review_clean(coalesce(p_name, ''));
  v_service  text := public.review_clean(coalesce(p_service, ''));
  v_quote    text := public.review_clean(coalesce(p_quote, ''));
  v_accept   text;
  v_auto     text;
  v_status   text;
  v_raw_ip   text;
  v_ip       text;
  v_ip_parts text[];
  v_n        integer;
begin
  -- 1) الاستقبال متوقف؟
  select value_ar into v_accept from public.site_settings where key = 'reviews_accept';
  if coalesce(v_accept, 'on') <> 'on' then
    raise exception 'استقبال التقييمات متوقف حاليًا. تقدر تتواصل مع المكتب على واتساب.'
      using errcode = '53400';
  end if;

  -- 2) الاسم
  if coalesce(p_anon, false) then
    v_name := 'فضّل عدم ذكر الاسم';
  end if;
  if char_length(v_name) < 2 then
    raise exception 'اكتب اسمك، حرفين على الأقل.' using errcode = '22023';
  end if;
  if char_length(v_name) > 60 then
    raise exception 'الاسم طويل أوي، خليه أقل من 60 حرف.' using errcode = '22023';
  end if;

  -- 3) نوع الخدمة (اختياري)
  if char_length(v_service) > 80 then
    raise exception 'نوع الخدمة طويل أوي.' using errcode = '22023';
  end if;

  -- 4) النص
  if char_length(v_quote) < 10 then
    raise exception 'اكتب تقييمك في 10 حروف على الأقل.' using errcode = '22023';
  end if;
  if char_length(v_quote) > 500 then
    raise exception 'التقييم أطول من 500 حرف. اختصره شوية.' using errcode = '22023';
  end if;

  -- 5) التقييم
  if p_rating is null or p_rating < 1 or p_rating > 5 then
    raise exception 'اختار تقييم من نجمة لـ 5 نجوم.' using errcode = '22023';
  end if;

  -- 6) IP مقنّع: بناخد أول عنوان في x-forwarded-for، ونشيل آخر جزء
  v_raw_ip := btrim(split_part(
    coalesce(nullif(current_setting('request.headers', true), ''), '{}')::json ->> 'x-forwarded-for', ',', 1));
  if position(':' in v_raw_ip) > 0 then
    v_ip_parts := string_to_array(v_raw_ip, ':');
    v_ip := array_to_string(v_ip_parts[1:least(4, array_length(v_ip_parts, 1))], ':') || '::';
  elsif v_raw_ip ~ '^[0-9]{1,3}(\.[0-9]{1,3}){3}$' then
    v_ip := regexp_replace(v_raw_ip, '\.[0-9]+$', '.0');
  else
    v_ip := '';
  end if;

  -- 7) منع التكرار: 3 تقييمات في الساعة من نفس العنوان، و20 في الساعة للموقع كله
  if v_ip <> '' then
    select count(*) into v_n
      from public.testimonials
     where ip_masked = v_ip and created_at > now() - interval '1 hour';
    if v_n >= 3 then
      raise exception 'وصلنا منك أكتر من 3 تقييمات في الساعة. جرّب تاني بعد شوية.'
        using errcode = '53400';
    end if;
  end if;

  select count(*) into v_n
    from public.testimonials
   where created_at > now() - interval '1 hour';
  if v_n >= 20 then
    raise exception 'وصلنا عدد كبير من التقييمات في وقت قصير. جرّب تاني بعد شوية.'
      using errcode = '53400';
  end if;

  -- 8) سقف الطابور: ما نسمحش بتكديس تقييمات قيد المراجعة أكتر من 25
  select count(*) into v_n from public.testimonials where status = 'pending';
  if v_n >= 25 then
    raise exception 'استقبال التقييمات متوقف مؤقتًا لحد ما المكتب يراجع اللي وصل. جرّب تاني بعدين.'
      using errcode = '53400';
  end if;

  -- 9) النشر التلقائي؟ الافتراضي: قيد المراجعة
  select value_ar into v_auto from public.site_settings where key = 'reviews_auto_publish';
  v_status := case when coalesce(v_auto, 'off') = 'on' then 'published' else 'pending' end;

  insert into public.testimonials
    (name_ar, role_ar, quote_ar, image_url, sort_order, status, service_ar, ip_masked, source_ar, rating)
  values
    (v_name, '', v_quote, '', 0, v_status, v_service, v_ip, 'نموذج الموقع', p_rating);

  return jsonb_build_object('ok', true, 'status', v_status);
end $fn$;

comment on function public.submit_review(text, boolean, text, text, integer) is
  'استقبال تقييم زائر: بينضف النص، بيتحقق من الأطوال والتقييم، بيحدد الحالة (قيد المراجعة افتراضيًا)، وبيخزن IP مقنّع. الزائر مالوش صلاحية كتابة مباشرة على الجدول.';

revoke all on function public.submit_review(text, boolean, text, text, integer) from public;
grant execute on function public.submit_review(text, boolean, text, text, integer) to anon, authenticated;

commit;

-- ------------------------------------------------------------
-- فحص بعد التنفيذ (لازم anon_can_insert_directly = false)
-- ------------------------------------------------------------
select (select count(*) from public.testimonials where status = 'pending')   as pending,
       (select count(*) from public.testimonials where status = 'published') as published,
       (select count(*) from public.testimonials where status = 'rejected')  as rejected,
       has_table_privilege('anon', 'public.testimonials', 'INSERT')         as anon_can_insert_directly,
       has_function_privilege('anon', 'public.submit_review(text,boolean,text,text,integer)', 'EXECUTE') as anon_can_submit,
       (select value_ar from public.site_settings where key = 'reviews_accept')       as reviews_accept,
       (select value_ar from public.site_settings where key = 'reviews_auto_publish') as reviews_auto_publish;
