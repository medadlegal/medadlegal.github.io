-- ============================================================
--  مِداد — إشعارات الحجز على تطبيق لوحة التحكم (Web Push)
--  جدول اشتراكات المتصفح + جدول إعدادات سرّي + تريجر الحجز الجديد.
--  آمن للتشغيل أكتر من مرة. يحتاج is_admin() من 01-hardening.sql
-- ============================================================
begin;

-- اشتراكات المتصفح: كل جهاز بيسجّل اشتراك واحد لكل endpoint
create table if not exists public.push_subscriptions (
  id          uuid primary key default gen_random_uuid(),
  created_at  timestamptz not null default now(),
  endpoint    text not null unique,
  p256dh      text not null,
  auth        text not null,
  ua          text,
  user_id     uuid,
  last_ok     timestamptz,
  last_error  text,
  fail_count  int not null default 0
);
create index if not exists push_subs_created_idx on public.push_subscriptions (created_at desc);

alter table public.push_subscriptions enable row level security;
revoke all on public.push_subscriptions from anon;
grant select, insert, update, delete on public.push_subscriptions to authenticated;

drop policy if exists push_subs_admin on public.push_subscriptions;
create policy push_subs_admin on public.push_subscriptions
  for all to authenticated using (public.is_admin()) with check (public.is_admin());

-- إعدادات سرّية للـWorker (مفتاح النداء). مفيش أي سياسة: مفيش قراءة غير
-- من service_role أو من دالة security definer.
create table if not exists public.push_config (
  key   text primary key,
  value text not null
);
alter table public.push_config enable row level security;
revoke all on public.push_config from anon, authenticated;

commit;
