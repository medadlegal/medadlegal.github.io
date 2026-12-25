-- =====================================================================
-- 09-admin-signins.sql — سجل الدخول للوحة تحكم مِداد
-- المستشار هو المالك الوحيد. الجدول ده بيسجل كل دخول ناجح للوحة:
-- الوقت، الجهاز، ونوع الدخول. القراءة والكتابة للأدمن بس، والزائر ممنوع.
-- idempotent: ينفع يتنفذ أكتر من مرة.
-- =====================================================================

create table if not exists public.admin_signins (
  id bigserial primary key,
  user_id uuid default auth.uid(),
  email text,
  at timestamptz not null default now(),
  ua text,
  device text,
  method text default 'password'
);

create index if not exists admin_signins_at_idx on public.admin_signins (at desc);

alter table public.admin_signins enable row level security;

-- مفيش أي صلاحية للزائر
revoke all on public.admin_signins from anon;
grant select, insert, delete on public.admin_signins to authenticated;
grant usage, select on sequence public.admin_signins_id_seq to authenticated;

drop policy if exists admin_signins_admin_read on public.admin_signins;
create policy admin_signins_admin_read on public.admin_signins
  for select to authenticated using (public.is_admin());

drop policy if exists admin_signins_admin_insert on public.admin_signins;
create policy admin_signins_admin_insert on public.admin_signins
  for insert to authenticated with check (public.is_admin());

drop policy if exists admin_signins_admin_delete on public.admin_signins;
create policy admin_signins_admin_delete on public.admin_signins
  for delete to authenticated using (public.is_admin());
