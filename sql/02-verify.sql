-- اختبارات قراءة/محاكاة بعد تشغيل 01-hardening.sql. كلها داخل transaction وبتنتهي بـ rollback (مفيش أثر).
begin;

-- 1) إخفاء الـ IP: يجب أن تظهر 203.0.113.0 و 2001:db8::  (بالنوعين: لو العمود inet بيطلع /32 وبيتشال)
select public.mask_ip_text('203.0.113.77')      as v4_plain,      -- 203.0.113.0
       public.mask_ip_text('203.0.113.77/32')   as v4_cidr,       -- 203.0.113.0
       public.mask_ip_text('2001:db8:aaaa:1::7') as v6,           -- 2001:db8::
       public.mask_ip_text('garbage')           as bad;           -- NULL

-- 2) الـ trigger على إدخال فعلي (بيتلغى بالـ rollback)
insert into public.visit_events (country, city, device, browser, page, referrer, ip, user_agent)
values ('EG','Tahta','mobile','Chrome','__test__','', '203.0.113.77', 'test');
select ip, page from public.visit_events where page = '__test__' order by created_at desc limit 1;  -- ip = 203.0.113.0

-- 3) هل increment_visits شغالة؟ (العدّاد يزيد 1 ثم rollback)
select count as before from public.visitor_stats where id = 1;
select public.increment_visits();
select count as after  from public.visitor_stats where id = 1;

-- 4) is_admin() بعد ما تحط الـ UUID: بتطلع true للأدمن و false لغيره (محاكاة JWT)
-- حط الـ UUID مكان <UUID> قبل ما تشغّل السطرين، وما تحفظش الملف بعد التعديل في git
-- select set_config('request.jwt.claims', '{"sub":"<UUID>","role":"authenticated"}', true);
-- select public.is_admin();   -- true
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}', true);
select public.is_admin();      -- false

-- 5) سياسات: لازم كل جدول فيه RLS مفعّل
select c.relname, c.relrowsecurity as rls
from pg_class c join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public'
  and c.relname in ('articles','site_settings','contact_links','library_files','article_revisions',
                    'visit_events','visitor_stats','visits_monthly','app_config')
order by 1;   -- كل الصفوف rls = true

-- 6) rollup: تشغيله مرتين ما يغيّرش visits_monthly (do nothing)
select public.rollup_visits(400);
select public.rollup_visits(400);

rollback;
