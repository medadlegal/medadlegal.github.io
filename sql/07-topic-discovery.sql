-- 07-topic-discovery.sql — جداول مرحلة «اكتشاف الموضوع» واختيار الموضوع بالموافقة
-- يُنفّذ مرة واحدة من Supabase → SQL Editor، بعد 01-hardening.sql (لأنه بيستخدم public.is_admin()).
--
-- القاعدة: الكتابة من GitHub Actions بمفتاح service فقط (بيتخطى RLS).
-- القراءة للوحة التحكم للمشرف بس. مفيش أي صلاحية للـ anon على الجداول دي.
-- مفيش أي مفتاح أو بيانات حقيقية هنا.

-- 1) سجل المواضيع: كل موضوع اختير أو اتنشر
create table if not exists public.topic_log (
  id          uuid primary key default gen_random_uuid(),
  topic       text not null,
  slug        text,
  area        text,
  score       numeric(5,2),
  scores      jsonb not null default '{}'::jsonb,
  sources     text[] not null default '{}',
  bucket      text,                       -- evergreen | trending
  chosen_by   text,                       -- me | auto
  chosen_at   timestamptz not null default now(),
  status      text not null default 'chosen',  -- chosen | published | failed | skipped
  article_url text,
  video_url   text
);
create index if not exists topic_log_chosen_at_idx on public.topic_log(chosen_at desc);
create index if not exists topic_log_slug_idx on public.topic_log(slug);

-- 2) طابور المواضيع اللي محتاجة وقائع موثقة
create table if not exists public.needs_facts (
  id          uuid primary key default gen_random_uuid(),
  topic       text not null,
  area        text,
  score       numeric(5,2),
  reason      text,
  sources     text[] not null default '{}',
  first_seen  date not null default current_date,
  times_seen  int not null default 1,
  unique (topic)
);
create index if not exists needs_facts_times_idx on public.needs_facts(times_seen desc);

-- 3) الاقتراحات اليومية (أعلى ١٠)
create table if not exists public.topic_proposals (
  id           uuid primary key default gen_random_uuid(),
  run_date     date not null,
  rank         int not null,
  topic        text not null,
  score        numeric(5,2),
  reasons      jsonb not null default '{}'::jsonb,
  facts_status text not null default 'missing',   -- ok | missing
  status       text not null default 'proposed',  -- proposed | chosen | skipped
  plan_date    date,                              -- للوضع الأسبوعي
  created_at   timestamptz not null default now(),
  unique (run_date, rank)
);
create index if not exists topic_proposals_run_idx on public.topic_proposals(run_date desc);

-- 4) حالة رسالة الموافقة في تليجرام (message_id و offset القراءة)
create table if not exists public.topic_approvals (
  run_date   date primary key,
  chat_id    text,
  message_id bigint,
  offset_val bigint not null default 0,
  status     text not null default 'sent',  -- sent | decided | timeout_auto | timeout_skip | weekly_approved
  updated_at timestamptz not null default now()
);

-- 5) RLS: مفعّل على كل الجداول، ومفيش أي policy للـ anon
alter table public.topic_log        enable row level security;
alter table public.needs_facts      enable row level security;
alter table public.topic_proposals  enable row level security;
alter table public.topic_approvals  enable row level security;

-- المشرف بس (لوحة التحكم) يقدر يقرا
do $$
declare t text;
begin
  foreach t in array array['topic_log', 'needs_facts', 'topic_proposals', 'topic_approvals']
  loop
    execute format('drop policy if exists %I on public.%I', t || '_admin_read', t);
    execute format('create policy %I on public.%I for select to authenticated using (public.is_admin())',
                   t || '_admin_read', t);
    execute format('revoke all on public.%I from anon', t);
    execute format('grant select on public.%I to authenticated', t);
  end loop;
end $$;

-- الكتابة: service_role بس (بيتخطى RLS). مفيش grant كتابة لأي دور تاني.

-- 6) فحص سريع بعد التنفيذ
-- select relname, relrowsecurity from pg_class where relname in
--   ('topic_log','needs_facts','topic_proposals','topic_approvals');
