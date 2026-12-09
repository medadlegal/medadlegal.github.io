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
