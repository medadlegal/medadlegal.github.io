-- ============================================================
--  مِداد — حد مساحة مرفقات الاستشارة + سجل التنضيف
--  الحد الافتراضي ٨٠٠ ميجا، والتنبيه عند ٧٠٪ (٥٦٠ ميجا).
--  لو الحد اتخطى: الطلب النصي يتحفظ والمرفقات تترفض برسالة للعميل.
--  آمن للتشغيل أكتر من مرة.
-- ============================================================
begin;

create table if not exists public.consult_storage_config (
  key text primary key,
  value text not null,
  updated_at timestamptz not null default now()
);
insert into public.consult_storage_config (key, value) values
  ('limit_mb','800'), ('warn_pct','70')
on conflict (key) do nothing;
alter table public.consult_storage_config enable row level security;
drop policy if exists csc_admin on public.consult_storage_config;
create policy csc_admin on public.consult_storage_config for select to authenticated using (true);

create table if not exists public.storage_cleanup_log (
  id bigserial primary key,
  bucket text not null,
  path text not null,
  bytes bigint,
  request_id uuid,
  reason text,
  deleted_by text,
  at timestamptz not null default now()
);
alter table public.storage_cleanup_log enable row level security;
drop policy if exists scl_read on public.storage_cleanup_log;
create policy scl_read on public.storage_cleanup_log for select to authenticated using (true);
drop policy if exists scl_insert on public.storage_cleanup_log;
create policy scl_insert on public.storage_cleanup_log for insert to authenticated with check (true);

-- استخدام مساحة مرفقات الاستشارة (بايت وعدد الملفات)
create or replace function public.consult_storage_usage()
returns jsonb language sql security definer set search_path = public, storage, pg_temp as $$
  select jsonb_build_object(
    'bytes', coalesce(sum((metadata->>'size')::bigint),0),
    'files', count(*)
  ) from storage.objects where bucket_id = 'consult-uploads';
$$;
revoke all on function public.consult_storage_usage() from public;
grant execute on function public.consult_storage_usage() to anon, authenticated;

-- نسخة الحفظ مع فحص المساحة: الطلب يتحفظ دايمًا، والمرفقات بس هي اللي بتترفض
create or replace function public.submit_consultation(
  p_name text, p_phone text, p_location text, p_topic text, p_details text,
  p_contact_pref text, p_consent boolean, p_files jsonb default '[]'::jsonb,
  p_hp text default null
) returns jsonb
language plpgsql security definer set search_path = public, storage, pg_temp as $$
declare
  v_id uuid;
  v_files jsonb := coalesce(p_files, '[]'::jsonb);
  v_file jsonb;
  v_limit bigint;
  v_used bigint;
  v_incoming bigint := 0;
  v_full boolean := false;
begin
  if p_hp is not null and length(btrim(p_hp)) > 0 then
    return jsonb_build_object('ok', false, 'error', 'spam');
  end if;
  if p_consent is not true then return jsonb_build_object('ok', false, 'error', 'consent'); end if;
  if p_name is null or length(btrim(p_name)) < 2 or length(p_name) > 80 then return jsonb_build_object('ok', false, 'error', 'name'); end if;
  if p_phone is null or p_phone !~ '^01[0125][0-9]{8}$' then return jsonb_build_object('ok', false, 'error', 'phone'); end if;
  if p_topic is null or length(btrim(p_topic)) < 2 or length(p_topic) > 80 then return jsonb_build_object('ok', false, 'error', 'topic'); end if;
  if p_details is null or length(btrim(p_details)) < 10 or length(p_details) > 2000 then return jsonb_build_object('ok', false, 'error', 'details'); end if;
  if jsonb_typeof(v_files) <> 'array' or jsonb_array_length(v_files) > 5 then return jsonb_build_object('ok', false, 'error', 'files'); end if;

  for v_file in select * from jsonb_array_elements(v_files) loop
    if coalesce(v_file->>'path','') not like 'inbox/%' then return jsonb_build_object('ok', false, 'error', 'files'); end if;
    if coalesce((v_file->>'size')::bigint, 0) > 10485760 then return jsonb_build_object('ok', false, 'error', 'size'); end if;
    v_incoming := v_incoming + coalesce((v_file->>'size')::bigint, 0);
  end loop;

  -- حد المساحة: لو الطلب هيتعدّى الحد، المرفقات تترفض والطلب يتحفظ من غيرها
  select coalesce(value,'800')::bigint * 1024 * 1024 into v_limit
    from public.consult_storage_config where key = 'limit_mb';
  v_limit := coalesce(v_limit, 800::bigint * 1024 * 1024);
  select coalesce(sum((metadata->>'size')::bigint),0) into v_used
    from storage.objects where bucket_id = 'consult-uploads';
  if jsonb_array_length(v_files) > 0 and (v_used + v_incoming) > v_limit then
    v_full := true;
    v_files := '[]'::jsonb;
  end if;

  insert into public.consultation_requests
    (name, phone, location, subject, message, contact_pref, consent, files, status, notes)
  values
    (btrim(p_name), btrim(p_phone), nullif(btrim(coalesce(p_location,'')),''),
     btrim(p_topic), btrim(p_details),
     coalesce(nullif(btrim(coalesce(p_contact_pref,'')),''), 'واتساب'),
     true, v_files, 'new',
     case when v_full then 'المرفقات اترفضت: مساحة المرفقات وصلت للحد.' else null end)
  returning id into v_id;

  return jsonb_build_object('ok', true, 'id', v_id, 'storage_full', v_full);
end $$;

revoke all on function public.submit_consultation(text,text,text,text,text,text,boolean,jsonb,text) from public;
grant execute on function public.submit_consultation(text,text,text,text,text,text,boolean,jsonb,text) to anon, authenticated;

commit;
