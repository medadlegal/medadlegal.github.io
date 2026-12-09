-- ============================================================
--  مِداد للمحاماة — تقوية أمان Supabase (RLS + is_admin + الزيارات + Storage)
--  شغّل الملف كله مرة واحدة من: Supabase → SQL Editor → New query → Run
--  آمن لو شغّلته أكتر من مرة، وآمن لو نسيت تحط الـ UUID (الموقع العام يفضل شغال)
--  ملحوظة: الملف مكتوب على أسماء الجداول والأعمدة الفعلية المستخدمة في app.html:
--    articles, site_settings, contact_links, library_files, article_revisions,
--    visit_events, visitor_stats   +   bucket: library
-- ============================================================

begin;

-- حارس: لو أي عمود متوقع مش موجود، الملف كله بيقف (rollback) قبل أي تعديل، ورسالة الخطأ بتقولك الناقص إيه
do $$
declare missing text;
begin
  select string_agg(t || '.' || c, ', ') into missing
  from (values ('visit_events','created_at'),('visit_events','country'),('visit_events','city'),('visit_events','device'),
               ('visit_events','browser'),('visit_events','page'),('visit_events','referrer'),('visit_events','ip'),
               ('visit_events','user_agent'),('visitor_stats','id'),('visitor_stats','count'),
               ('articles','published'),('articles','slug'),('library_files','published'),('contact_links','published')) v(t,c)
  where not exists (select 1 from information_schema.columns
                    where table_schema='public' and table_name=v.t and column_name=v.c);
  if missing is not null then
    raise exception 'أعمدة ناقصة (ابعتها للمطوّر): %', missing;
  end if;
end $$;

-- ------------------------------------------------------------
-- 0) مكان الـ UUID بتاعك (مش في الكود، ولا حد يقدر يقراه)
--    بعد تشغيل الملف: شغّل السطر الموجود في آخر الملف بعد ما تحط الـ UUID
-- ------------------------------------------------------------
create table if not exists public.app_config (
  key        text primary key,
  value      text not null default '',
  updated_at timestamptz not null default now()
);
alter table public.app_config enable row level security;
revoke all on public.app_config from anon, authenticated;
insert into public.app_config(key, value) values ('admin_uid', '')
  on conflict (key) do nothing;

-- ------------------------------------------------------------
-- 1) is_admin(): مستخدم واحد بس هو الأدمن
--    بتقرا الـ UUID من app_config، ولو الحقل فاضي بترجّع false (مش خطأ)
--    يعني مفيش خطر إن الموقع يقع لو الـ UUID مش متحطوط
-- ------------------------------------------------------------
create or replace function public.is_admin()
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1
    from public.app_config c
    where c.key = 'admin_uid'
      and c.value <> ''
      and lower(c.value) = auth.uid()::text
  );
$$;
revoke all on function public.is_admin() from public;
grant execute on function public.is_admin() to anon, authenticated;

-- ------------------------------------------------------------
-- 2) عمود الأرشفة (حذف ناعم) + فهارس + updated_at تلقائي
-- ------------------------------------------------------------
alter table public.articles add column if not exists archived_at timestamptz;
create index if not exists articles_slug_idx      on public.articles (slug);
create index if not exists articles_published_idx on public.articles (published, created_at desc);
create index if not exists articles_archived_idx  on public.articles (archived_at);

create or replace function public.touch_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists trg_articles_touch on public.articles;
create trigger trg_articles_touch
  before update on public.articles
  for each row execute function public.touch_updated_at();

-- site_settings: عمود يحدد الإعداد اللي يظهر للعامة (زي رقم التحويل اللي شيلناه)
alter table public.site_settings add column if not exists is_public boolean not null default true;
update public.site_settings set is_public = false where key in ('phone_pay');

-- ------------------------------------------------------------
-- 3) RLS على كل الجداول + منح الصلاحيات الأساسية
-- ------------------------------------------------------------
alter table public.articles         enable row level security;
alter table public.site_settings    enable row level security;
alter table public.contact_links    enable row level security;
alter table public.library_files    enable row level security;
alter table public.article_revisions enable row level security;
alter table public.visit_events     enable row level security;
alter table public.visitor_stats    enable row level security;

grant select on public.articles      to anon;
grant select on public.site_settings to anon;
grant select on public.contact_links to anon;
grant select on public.library_files to anon;

grant select, insert, update, delete on public.articles          to authenticated;
grant select, insert, update, delete on public.site_settings     to authenticated;
grant select, insert, update, delete on public.contact_links     to authenticated;
grant select, insert, update, delete on public.library_files     to authenticated;
grant select, insert, update, delete on public.article_revisions to authenticated;
grant select on public.visit_events  to authenticated;
grant select on public.visitor_stats to authenticated;

revoke insert, update, delete on public.articles          from anon;
revoke insert, update, delete on public.site_settings     from anon;
revoke insert, update, delete on public.contact_links     from anon;
revoke insert, update, delete on public.library_files     from anon;
revoke insert, update, delete on public.article_revisions from anon;
revoke select, update, delete on public.visit_events      from anon;
revoke insert, update, delete on public.visitor_stats     from anon;

-- مسح أي سياسة قديمة على الجداول دي، عشان الحالة تبقى معروفة ومش متكررة
do $$
declare r record;
begin
  for r in
    select schemaname, tablename, policyname
    from pg_policies
    where schemaname = 'public'
      and tablename in ('articles','site_settings','contact_links','library_files',
                        'article_revisions','visit_events','visitor_stats','visits_monthly')
  loop
    execute format('drop policy if exists %I on %I.%I', r.policyname, r.schemaname, r.tablename);
  end loop;
end $$;

-- ------------------------------------------------------------
-- 4) السياسات
-- ------------------------------------------------------------

-- (c) المقالات: الزائر يقرا المنشور بس، والكتابة للأدمن بس
create policy articles_public_read on public.articles
  for select to anon, authenticated
  using (published is true and archived_at is null);
create policy articles_admin_read on public.articles
  for select to authenticated using (public.is_admin());
create policy articles_admin_insert on public.articles
  for insert to authenticated with check (public.is_admin());
create policy articles_admin_update on public.articles
  for update to authenticated using (public.is_admin()) with check (public.is_admin());
create policy articles_admin_delete on public.articles
  for delete to authenticated using (public.is_admin());

-- (d) الإعدادات: قراءة عامة للحاجات اللي بتظهر في الموقع بس
create policy site_settings_public_read on public.site_settings
  for select to anon, authenticated using (is_public is true);
create policy site_settings_admin_read on public.site_settings
  for select to authenticated using (public.is_admin());
create policy site_settings_admin_insert on public.site_settings
  for insert to authenticated with check (public.is_admin());
create policy site_settings_admin_update on public.site_settings
  for update to authenticated using (public.is_admin()) with check (public.is_admin());
create policy site_settings_admin_delete on public.site_settings
  for delete to authenticated using (public.is_admin());

-- (d) روابط التواصل: الزائر يشوف الظاهر بس
create policy contact_links_public_read on public.contact_links
  for select to anon, authenticated using (published is true);
create policy contact_links_admin_read on public.contact_links
  for select to authenticated using (public.is_admin());
create policy contact_links_admin_insert on public.contact_links
  for insert to authenticated with check (public.is_admin());
create policy contact_links_admin_update on public.contact_links
  for update to authenticated using (public.is_admin()) with check (public.is_admin());
create policy contact_links_admin_delete on public.contact_links
  for delete to authenticated using (public.is_admin());

-- ملفات المكتبة: الزائر يشوف المنشور بس
create policy library_files_public_read on public.library_files
  for select to anon, authenticated using (published is true);
create policy library_files_admin_read on public.library_files
  for select to authenticated using (public.is_admin());
create policy library_files_admin_insert on public.library_files
  for insert to authenticated with check (public.is_admin());
create policy library_files_admin_update on public.library_files
  for update to authenticated using (public.is_admin()) with check (public.is_admin());
create policy library_files_admin_delete on public.library_files
  for delete to authenticated using (public.is_admin());

-- سجل نسخ المقالات: للأدمن بس (مفيش أي قراءة عامة)
create policy article_revisions_admin_read on public.article_revisions
  for select to authenticated using (public.is_admin());
create policy article_revisions_admin_insert on public.article_revisions
  for insert to authenticated with check (public.is_admin());
create policy article_revisions_admin_update on public.article_revisions
  for update to authenticated using (public.is_admin()) with check (public.is_admin());
create policy article_revisions_admin_delete on public.article_revisions
  for delete to authenticated using (public.is_admin());

-- (e) الزيارات: مفيش قراءة عامة خالص، والأدمن بس هو اللي يقرا
create policy visit_events_admin_read on public.visit_events
  for select to authenticated using (public.is_admin());
create policy visitor_stats_admin_read on public.visitor_stats
  for select to authenticated using (public.is_admin());

-- ------------------------------------------------------------
-- 5) حماية جدول الزيارات: حدود أطوال + إخفاء IP + منع الزيارة الفاضية
--    (الحدود بتتحط NOT VALID عشان الصفوف القديمة ما توقفش الملف)
-- ------------------------------------------------------------
do $$
declare
  cond text := '';
  col  text;
  cols text[] := array['country','city','device','browser','page','referrer','ip','user_agent'];
  lims int[]  := array[60,80,30,40,200,300,64,400];
  i int;
begin
  for i in 1..array_length(cols,1) loop
    if exists (select 1 from information_schema.columns
               where table_schema='public' and table_name='visit_events' and column_name=cols[i]) then
      cond := cond || case when cond = '' then '' else ' and ' end
              || format('length(coalesce(%I::text,'''')) <= %s', cols[i], lims[i]);
    end if;
  end loop;
  if cond <> '' then
    execute 'alter table public.visit_events drop constraint if exists visit_events_limits_chk';
    execute 'alter table public.visit_events add constraint visit_events_limits_chk check (' || cond || ') not valid';
  end if;
end $$;

-- دالة بتنضّف كل صف جديد: تقص النصوص الطويلة وتقنّع الـ IP
-- (b) نوع inet بيتحوّل لنص بـ host() فيشيل اللاحقة /32 أو /128، وبعدين نقنّع، وبنرجّع القيمة بنفس نوع العمود
create or replace function public.mask_ip_text(raw text)
returns text language plpgsql immutable as $$
declare t text := raw; parts text[];
begin
  if t is null or t = '' then return t; end if;
  t := regexp_replace(t, '/\d+$', '');          -- شيل لاحقة الشبكة لو موجودة
  if position(':' in t) > 0 then                   -- IPv6: أول مجموعتين بس
    parts := string_to_array(t, ':');
    return coalesce(nullif(parts[1],''),'0') || ':' || coalesce(nullif(parts[2],''),'0') || '::';
  elsif t ~ '^\d{1,3}(\.\d{1,3}){3}$' then        -- IPv4: آخر رقم 0
    return regexp_replace(t, '\.\d+$', '.0');
  end if;
  return null;                                     -- شكل غير مفهوم: ما نخزّنوش
end $$;

create or replace function public.visit_events_sanitize()
returns trigger language plpgsql as $$
declare masked text;
begin
  new.country    := left(coalesce(new.country,''), 60);
  new.city       := left(coalesce(new.city,''), 80);
  new.device     := left(coalesce(new.device,''), 30);
  new.browser    := left(coalesce(new.browser,''), 40);
  new.page       := left(coalesce(new.page,''), 200);
  new.referrer   := left(coalesce(new.referrer,''), 300);
  new.user_agent := left(coalesce(new.user_agent,''), 400);

  if new.ip is null then
    begin
      masked := split_part(coalesce((current_setting('request.headers', true)::json)->>'x-forwarded-for',''), ',', 1);
      if masked <> '' then new.ip := trim(masked); end if;
    exception when others then null; end;
  end if;
  if new.ip is not null then
    -- new.ip::text صالح للنوعين (text و inet)؛ لو inet بيطلع '1.2.3.4/32' والدالة بتشيل اللاحقة
    masked := public.mask_ip_text(new.ip::text);
    -- نسخة 'inet': لو القيمة فيها ':' أو IPv4 كامل بيتحول تلقائيًا (cast صريح بالنوع الفعلي للعمود)
    new.ip := masked;
  end if;
  return new;
end $$;

drop trigger if exists trg_visit_events_sanitize on public.visit_events;
create trigger trg_visit_events_sanitize
  before insert on public.visit_events
  for each row execute function public.visit_events_sanitize();

-- إدخال مباشر للزائر ممنوع افتراضيًا: الزيارة بتتسجل من الـ Edge Function
-- (record-visit) بمفتاح سيرفر، فمش محتاجين صلاحية INSERT للزائر.
-- لو حبيت تسمح بالكتابة المباشرة من المتصفح، شيل الكومنت عن السطرين دول:
-- grant insert on public.visit_events to anon;
-- create policy visit_events_anon_insert on public.visit_events
--   for insert to anon with check (created_at is not null);

-- ------------------------------------------------------------
-- 6) تلخيص شهري + تقليم الزيارات (بدل ما الجدول يكبر لحد 500MB)
-- ------------------------------------------------------------
create table if not exists public.visits_monthly (
  month      date primary key,
  visits     bigint not null default 0,
  updated_at timestamptz not null default now()
);
alter table public.visits_monthly enable row level security;
grant select on public.visits_monthly to authenticated;
create policy visits_monthly_admin_read on public.visits_monthly
  for select to authenticated using (public.is_admin());

-- مدة الاحتفاظ: 400 يوم من الزيارات التفصيلية (أكتر من سنة كاملة، عشان مقارنة نفس الشهر بالعام اللي فات).
-- الأشهر الأقدم بتفضل كأرقام مجمّعة في visits_monthly. المعامل بيتحول لحد أدنى 90 يوم بس، مفيش greatest(...,400) مخفية.
-- (a) on conflict do nothing: الشهر اللي اتلخّص قبل كده ما بيتلمسش، فمفيش تصفير لشهر الحد الفاصل.
create or replace function public.rollup_visits(retention_days int default 400)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  keep_days int := greatest(coalesce(retention_days, 400), 90);
  cut timestamptz := now() - make_interval(days => greatest(coalesce(retention_days, 400), 90));
begin
  -- نلخّص الشهور الكاملة اللي هتتقلّم بس (قبل حد الاحتفاظ)، ولو الشهر متلخّص قبل كده نسيبه
  insert into public.visits_monthly (month, visits, updated_at)
  select date_trunc('month', created_at)::date, count(*), now()
  from public.visit_events
  where created_at < least(cut, date_trunc('month', now()))
  group by 1
  on conflict (month) do nothing;

  -- نحذف بس الأحداث اللي شهرها اتلخّص فعلًا
  delete from public.visit_events e
  where e.created_at < cut
    and exists (select 1 from public.visits_monthly m
                where m.month = date_trunc('month', e.created_at)::date);

  return jsonb_build_object(
    'retention_days', keep_days,
    'deleted_before', cut,
    'monthly_rows',   (select count(*) from public.visits_monthly),
    'events_left',    (select count(*) from public.visit_events)
  );
end $$;
revoke all on function public.rollup_visits(int) from public, anon, authenticated;

-- جدولة يومية لو إضافة pg_cron مفعّلة (Database → Extensions → pg_cron)
do $$
begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    if exists (select 1 from cron.job where jobname = 'medad_visits_rollup') then
      perform cron.unschedule('medad_visits_rollup');
    end if;
    perform cron.schedule('medad_visits_rollup', '15 3 * * *',
                          $cron$select public.rollup_visits(400)$cron$);
  end if;
exception when others then
  raise notice 'مقدرناش نجدول pg_cron: % — شغّل الدالة يدويًا أو فعّل الإضافة', sqlerrm;
end $$;

-- ------------------------------------------------------------
-- 6b) (c) تسجيل الزيارات: دوال security definer للزائر بدل صلاحيات كتابة على الجداول
--     increment_visits(): عدّاد الزيارات (visitor_stats id=1، عمود count). بتتكتب هنا عشان ما تتكسرش بعد سحب الصلاحيات.
--     record_visit(...): بديل بـ RPC لو الـ Edge Function record-visit وقفت. الـ IP بيتاخد من هيدر الطلب والـ trigger بيقنّعه.
-- ------------------------------------------------------------
create or replace function public.increment_visits()
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  insert into public.visitor_stats (id, count) values (1, 1)
  on conflict (id) do update set count = public.visitor_stats.count + 1;
end $$;
revoke all on function public.increment_visits() from public;
grant execute on function public.increment_visits() to anon, authenticated;

create or replace function public.record_visit(p_page text default '', p_referrer text default '',
                                                p_country text default '', p_city text default '',
                                                p_device text default '', p_browser text default '')
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare hdr json;
begin
  begin hdr := current_setting('request.headers', true)::json; exception when others then hdr := null; end;
  insert into public.visit_events (country, city, device, browser, page, referrer, ip, user_agent)
  values (left(coalesce(p_country,''),60), left(coalesce(p_city,''),80), left(coalesce(p_device,''),30),
          left(coalesce(p_browser,''),40), left(coalesce(p_page,''),200), left(coalesce(p_referrer,''),300),
          null, left(coalesce(hdr->>'user-agent',''),400));
end $$;
revoke all on function public.record_visit(text,text,text,text,text,text) from public;
grant execute on function public.record_visit(text,text,text,text,text,text) to anon, authenticated;

-- ------------------------------------------------------------
-- 7) إحصاءات اللوحة في طلب واحد (بدل عشرات الطلبات)
-- ------------------------------------------------------------
create or replace function public.admin_visits_summary()
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare out jsonb;
begin
  if not public.is_admin() then
    raise exception 'not allowed' using errcode = '42501';
  end if;

  with ev as (
    select *
    from public.visit_events
    where coalesce(page,'') <> '__test__'
      and coalesce(page,'') !~* '^article/[0-9a-f]{8}-[0-9a-f]{4}-'
  )
  select jsonb_build_object(
    'total',  (select count(*) from ev),
    'today',  (select count(*) from ev where created_at >= date_trunc('day', now())),
    'last7',  (select count(*) from ev where created_at >= now() - interval '7 days'),
    'daily',  (select coalesce(jsonb_agg(jsonb_build_object('d', d, 'c', c) order by d), '[]'::jsonb)
               from (
                 select gs::date as d, count(e.created_at) as c
                 from generate_series(date_trunc('day', now()) - interval '13 days',
                                      date_trunc('day', now()), interval '1 day') gs
                 left join ev e
                   on e.created_at >= gs and e.created_at < gs + interval '1 day'
                 group by 1
               ) t),
    'countries', (select coalesce(jsonb_agg(j order by (j->>'c')::int desc), '[]'::jsonb)
                  from (select jsonb_build_object('v', coalesce(nullif(country,''),'غير معروف'),
                                                  'c', count(*)) j
                        from ev group by 1) s),
    'cities',    (select coalesce(jsonb_agg(j order by (j->>'c')::int desc), '[]'::jsonb)
                  from (select jsonb_build_object('v', coalesce(nullif(city,''),'غير معروف'),
                                                  'c', count(*)) j
                        from ev group by 1) s),
    'devices',   (select coalesce(jsonb_agg(j order by (j->>'c')::int desc), '[]'::jsonb)
                  from (select jsonb_build_object('v', coalesce(nullif(device,''),'غير معروف'),
                                                  'c', count(*)) j
                        from ev group by 1) s),
    'browsers',  (select coalesce(jsonb_agg(j order by (j->>'c')::int desc), '[]'::jsonb)
                  from (select jsonb_build_object('v', coalesce(nullif(browser,''),'غير معروف'),
                                                  'c', count(*)) j
                        from ev group by 1) s),
    'referrers', (select coalesce(jsonb_agg(j order by (j->>'c')::int desc), '[]'::jsonb)
                  from (select jsonb_build_object('v', coalesce(nullif(referrer,''),'مباشر'),
                                                  'c', count(*)) j
                        from ev group by 1) s),
    'pages',     (select coalesce(jsonb_agg(j order by (j->>'c')::int desc), '[]'::jsonb)
                  from (select jsonb_build_object('v', coalesce(nullif(page,''),'الرئيسية'),
                                                  'c', count(*)) j
                        from ev group by 1 limit 12) s),
    'top_article', (select to_jsonb(x) from (
                      select page as v, count(*) as c
                      from ev where page like 'article/%'
                      group by 1 order by 2 desc limit 1) x),
    'recent',    (select coalesce(jsonb_agg(jsonb_build_object(
                      't', created_at, 'country', country, 'city', city, 'device', device,
                      'browser', browser, 'page', page, 'referrer', referrer, 'ip', ip)
                      order by created_at desc), '[]'::jsonb)
                  from (select * from ev order by created_at desc limit 40) r),
    'size_bytes', pg_total_relation_size('public.visit_events'),
    'monthly',   (select coalesce(jsonb_agg(jsonb_build_object('m', month, 'c', visits)
                                            order by month), '[]'::jsonb)
                  from public.visits_monthly)
  ) into out;

  return out;
end $$;
revoke all on function public.admin_visits_summary() from public, anon;
grant execute on function public.admin_visits_summary() to authenticated;

commit;

-- ------------------------------------------------------------
-- 8) Storage: bucket "library" — PDF بس، 10MB، والرفع للأدمن بس
--    (معاملة مستقلة: لو صلاحياتك على storage.objects مش كافية، الباقي
--     يفضل مطبّق وبيظهر تنبيه بدل ما الملف كله يترجع)
-- ------------------------------------------------------------
do $$
begin
  insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
  values ('library', 'library', true, 10485760, array['application/pdf'])
  on conflict (id) do update
    set public = true,
        file_size_limit = 10485760,
        allowed_mime_types = array['application/pdf'];
  raise notice 'bucket library: OK';
exception when others then
  raise notice 'مقدرناش نظبط الـ bucket (%): اعمله من Storage → library → Settings', sqlerrm;
end $$;

do $$
declare r record;
begin
  for r in
    select policyname from pg_policies
    where schemaname = 'storage' and tablename = 'objects'
      and (coalesce(qual,'') ilike '%library%' or coalesce(with_check,'') ilike '%library%')
  loop
    execute format('drop policy %I on storage.objects', r.policyname);
  end loop;

  execute $p$create policy library_admin_insert on storage.objects
    for insert to authenticated
    with check (bucket_id = 'library' and public.is_admin())$p$;
  execute $p$create policy library_admin_update on storage.objects
    for update to authenticated
    using (bucket_id = 'library' and public.is_admin())
    with check (bucket_id = 'library' and public.is_admin())$p$;
  execute $p$create policy library_admin_delete on storage.objects
    for delete to authenticated
    using (bucket_id = 'library' and public.is_admin())$p$;
  execute $p$create policy library_public_read on storage.objects
    for select to anon, authenticated
    using (bucket_id = 'library')$p$;
  raise notice 'storage policies: OK';
exception when others then
  raise notice 'سياسات الـ storage محتاجة تتظبط من لوحة Supabase (Storage → Policies): %', sqlerrm;
end $$;

-- ############ جزء الحجوزات (03-bookings.sql) ############
-- ============================================================
--  مِداد للمحاماة — حجز استشارة أونلاين (جدول bookings + دالة الإرسال)
--  يحتاج is_admin() (من 01-hardening.sql). آمن للتشغيل أكتر من مرة.
--  الزائر ما بيكتبش في الجدول مباشرة: بيستدعي submit_booking() بس.
--  القراءة والتعديل للأدمن بس. مفيش حذف.
-- ============================================================
begin;

create table if not exists public.bookings (
  id          uuid primary key default gen_random_uuid(),
  created_at  timestamptz not null default now(),
  name        text not null check (char_length(name) between 2 and 80),
  phone       text not null check (phone ~ '^01[0125][0-9]{8}$'),
  service     text not null check (char_length(service) between 2 and 80),
  day         date not null,
  slot        text not null check (slot ~ '^[0-2][0-9]:00$'),
  notes       text check (notes is null or char_length(notes) <= 500),
  status      text not null default 'new' check (status in ('new','contacted','closed')),
  updated_at  timestamptz not null default now()
);
create index if not exists bookings_created_idx on public.bookings (created_at desc);
create index if not exists bookings_phone_idx   on public.bookings (phone, created_at desc);

alter table public.bookings enable row level security;
revoke all on public.bookings from anon, authenticated;
grant select, update on public.bookings to authenticated;

drop policy if exists bookings_admin_select on public.bookings;
create policy bookings_admin_select on public.bookings
  for select to authenticated using (public.is_admin());
drop policy if exists bookings_admin_update on public.bookings;
create policy bookings_admin_update on public.bookings
  for update to authenticated using (public.is_admin()) with check (public.is_admin());
-- لا توجد سياسة insert/delete: الإدخال عبر submit_booking() فقط.

-- الأدمن يقدر يغيّر الحالة بس (مش بيانات العميل)
create or replace function public.bookings_guard_update()
returns trigger language plpgsql as $$
begin
  if new.name is distinct from old.name or new.phone is distinct from old.phone
     or new.service is distinct from old.service or new.day is distinct from old.day
     or new.slot is distinct from old.slot or new.notes is distinct from old.notes
     or new.created_at is distinct from old.created_at or new.id is distinct from old.id then
    raise exception 'مسموح بتغيير الحالة فقط';
  end if;
  new.updated_at := now();
  return new;
end $$;
drop trigger if exists bookings_guard_update on public.bookings;
create trigger bookings_guard_update before update on public.bookings
  for each row execute function public.bookings_guard_update();

-- ------------------------------------------------------------
-- submit_booking: الدالة الوحيدة اللي الزائر يقدر يستدعيها
--   honeypot: لو p_hp مش فاضي، بترجّع ok من غير ما تحفظ (البوت ما يعرفش)
--   منع التكرار: نفس الموبايل خلال 10 دقايق => status = 'duplicate'
-- ------------------------------------------------------------
create or replace function public.submit_booking(
  p_name text, p_phone text, p_service text, p_day date, p_slot text,
  p_notes text default null, p_hp text default null)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_phone text;
  v_name  text := btrim(coalesce(p_name,''));
  v_serv  text := btrim(coalesce(p_service,''));
  v_notes text := nullif(btrim(coalesce(p_notes,'')),'');
  v_id    uuid;
begin
  if coalesce(p_hp,'') <> '' then
    return jsonb_build_object('ok', true);
  end if;

  -- تنظيف الموبايل: أرقام فقط، ويقبل 0020 / +20 / 20 قبل الرقم
  v_phone := regexp_replace(coalesce(p_phone,''), '[^0-9]', '', 'g');
  v_phone := regexp_replace(v_phone, '^(0020|20)', '0');
  if v_phone !~ '^01[0125][0-9]{8}$' then
    return jsonb_build_object('ok', false, 'error', 'phone');
  end if;
  if char_length(v_name) not between 2 and 80 then
    return jsonb_build_object('ok', false, 'error', 'name');
  end if;
  if char_length(v_serv) not between 2 and 80 then
    return jsonb_build_object('ok', false, 'error', 'service');
  end if;
  if v_notes is not null and char_length(v_notes) > 500 then
    return jsonb_build_object('ok', false, 'error', 'notes');
  end if;
  if p_day is null
     or p_day < (now() at time zone 'Africa/Cairo')::date
     or p_day > (now() at time zone 'Africa/Cairo')::date + 60 then
    return jsonb_build_object('ok', false, 'error', 'day');
  end if;
  if coalesce(p_slot,'') !~ '^([01][0-9]|2[0-3]):00$' then
    return jsonb_build_object('ok', false, 'error', 'slot');
  end if;

  if exists (select 1 from public.bookings
             where phone = v_phone and created_at > now() - interval '10 minutes') then
    return jsonb_build_object('ok', false, 'error', 'duplicate');
  end if;

  insert into public.bookings (name, phone, service, day, slot, notes)
  values (v_name, v_phone, v_serv, p_day, p_slot, v_notes)
  returning id into v_id;

  return jsonb_build_object('ok', true);
end $$;
revoke all on function public.submit_booking(text,text,text,date,text,text,text) from public;
grant execute on function public.submit_booking(text,text,text,date,text,text,text) to anon, authenticated;

commit;


-- ============================================================
--  الخطوة الأخيرة (لازم تعملها بنفسك): حط الـ UUID بتاعك
--  هاته من: Authentication → Users → اضغط على المستخدم بتاعك → User UID
--  بعدين شغّل السطر ده لوحده بعد ما تبدّل النص:
--
--  update public.app_config
--     set value = 'ضع-هنا-UUID-بتاعك', updated_at = now()
--   where key = 'admin_uid';
--
--  وللتأكد إن كل حاجة اتظبطت شغّل:
--
--  select key, value from public.app_config where key = 'admin_uid';
--  select tablename, policyname, cmd from pg_policies
--   where schemaname = 'public' order by tablename, policyname;
-- ============================================================
