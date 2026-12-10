-- 04-automation.sql — جداول خط إنتاج المحتوى (مِداد)
-- يُنفّذ مرة واحدة من Supabase → SQL Editor، بعد 01-hardening.sql (لأنه بيستخدم public.is_admin()).
-- مفيش أي بيانات حقيقية هنا، ومفيش أي مفتاح.

-- 1) إعدادات الأتمتة (ختم الفيديو، المواعيد، قائمة النطق، النبرة)
create table if not exists public.auto_settings (
  key         text primary key,
  value       jsonb not null default '{}'::jsonb,
  updated_at  timestamptz not null default now()
);

-- 2) المواضيع اللي المستشار بيدخلها
create table if not exists public.auto_topics (
  id          uuid primary key default gen_random_uuid(),
  title       text not null,
  area        text,
  note        text,
  slug        text,
  status      text not null default 'pending',
  -- pending | generating | ready | needs_fix | approved | publishing | published | failed
  created_at  timestamptz not null default now(),
  created_by  uuid
);
create index if not exists auto_topics_status_idx on public.auto_topics(status, created_at desc);

-- 3) التشغيلات (كل مرة النظام بيشتغل على موضوع)
create table if not exists public.auto_jobs (
  id          uuid primary key default gen_random_uuid(),
  topic_id    uuid not null references public.auto_topics(id) on delete cascade,
  status      text not null default 'queued',
  -- queued | running | ready | needs_fix | approved | publishing | published | failed
  stage       text,
  error       text,
  run_url     text,
  attempts    int not null default 0,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create index if not exists auto_jobs_topic_idx on public.auto_jobs(topic_id, created_at desc);
create index if not exists auto_jobs_status_idx on public.auto_jobs(status);

-- 4) المخرجات: مقال، سكريبت ريل، سكريبت أفقي، بيانات كل منصة، صورة مصغرة
create table if not exists public.auto_assets (
  id          uuid primary key default gen_random_uuid(),
  job_id      uuid not null references public.auto_jobs(id) on delete cascade,
  kind        text not null,
  -- article | script_reel | script_wide | meta_youtube | meta_tiktok | thumb | srt | video
  body        jsonb not null,
  created_at  timestamptz not null default now()
);
create index if not exists auto_assets_job_idx on public.auto_assets(job_id, kind);

-- 5) تقرير المراجعة: خمسة بنود، وأي بند فاشل بيوقف النشر
create table if not exists public.auto_reviews (
  id           uuid primary key default gen_random_uuid(),
  job_id       uuid not null references public.auto_jobs(id) on delete cascade,
  legal_ok     boolean not null default false,
  language_ok  boolean not null default false,
  policy_ok    boolean not null default false,
  match_ok     boolean not null default false,
  output_ok    boolean not null default false,
  passed       boolean generated always as (legal_ok and language_ok and policy_ok and match_ok and output_ok) stored,
  notes        jsonb not null default '[]'::jsonb,
  created_at   timestamptz not null default now()
);
create index if not exists auto_reviews_job_idx on public.auto_reviews(job_id, created_at desc);

-- 6) سجل النشر: كل رابط اتنشر فين ومتى
create table if not exists public.auto_publications (
  id           uuid primary key default gen_random_uuid(),
  job_id       uuid not null references public.auto_jobs(id) on delete cascade,
  platform     text not null,   -- site | youtube | youtube_short | tiktok
  state        text not null default 'pending',  -- pending | done | failed | manual
  url          text,
  external_id  text,
  note         text,
  published_at timestamptz,
  created_at   timestamptz not null default now()
);
create index if not exists auto_publications_job_idx on public.auto_publications(job_id);

-- ===== الصلاحيات =====
-- المستشار بس (is_admin) يقرأ ويكتب من اللوحة. حساب الخدمة (service_role) بيتجاوز RLS تلقائيًا.
-- الزائر العادي (anon) مالوش أي وصول.

alter table public.auto_settings     enable row level security;
alter table public.auto_topics       enable row level security;
alter table public.auto_jobs         enable row level security;
alter table public.auto_assets       enable row level security;
alter table public.auto_reviews      enable row level security;
alter table public.auto_publications enable row level security;

do $$
declare t text;
begin
  foreach t in array array['auto_settings','auto_topics','auto_jobs','auto_assets','auto_reviews','auto_publications']
  loop
    execute format('drop policy if exists %I on public.%I', t || '_admin_all', t);
    execute format(
      'create policy %I on public.%I for all to authenticated using (public.is_admin()) with check (public.is_admin())',
      t || '_admin_all', t);
  end loop;
end $$;

revoke all on public.auto_settings, public.auto_topics, public.auto_jobs,
              public.auto_assets, public.auto_reviews, public.auto_publications from anon;

-- لازم grant صريح للـ authenticated: RLS لوحدها مش كفاية، ومن غير السطر ده كل طلب
-- بيرجع 42501 permission denied قبل ما الـ policy تتقيّم أصلًا.
grant select, insert, update, delete on public.auto_settings, public.auto_topics, public.auto_jobs,
      public.auto_assets, public.auto_reviews, public.auto_publications to authenticated;

-- ===== إعدادات افتراضية =====
insert into public.auto_settings(key, value) values
  ('video_end_card', '{
     "tagline": "اسأل قبل ما تقرر",
     "name": "الأستاذ محمود هشام — المحامي",
     "whatsapp": "01035718878",
     "site": "medadlegal.github.io"
   }'::jsonb),
  ('schedule', '{"days": [0,1,2,3,4,6], "time": "18:00", "timezone": "Africa/Cairo"}'::jsonb),
  ('pronunciation', '{"قائمة": []}'::jsonb),
  ('voice', '{"name": "Charon"}'::jsonb)
on conflict (key) do nothing;

-- تحقق سريع
select 'auto tables' as check, count(*) as tables
from information_schema.tables
where table_schema = 'public' and table_name like 'auto\_%';
