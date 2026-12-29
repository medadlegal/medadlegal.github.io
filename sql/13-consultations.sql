-- ============================================================
--  مِداد — نموذج طلب الاستشارة بالمرفقات
--  الجدول consultation_requests موجود من قبل؛ الملف ده بيضيف الأعمدة
--  اللي النموذج الجديد بيحتاجها، والـRPC اللي بيحفظ الطلب، والـbucket
--  الخاص بالمرفقات وصلاحياته. آمن للتشغيل أكتر من مرة.
--  ملاحظة: المرفقات بتترفع من المتصفح لـbucket خاص (consult-uploads)
--  تحت مسار inbox/ قبل نداء الـRPC، والـRPC بيتحقق من المسار والحجم.
-- ============================================================
begin;

alter table public.consultation_requests
  add column if not exists location text,
  add column if not exists contact_pref text,
  add column if not exists files jsonb not null default '[]'::jsonb,
  add column if not exists seen_at timestamptz;

-- القراءة والتحديث للمكتب بس (authenticated). الإدخال للزوار عن طريق الـRPC.
drop policy if exists cr_admin_read on public.consultation_requests;
create policy cr_admin_read on public.consultation_requests
  for select to authenticated using (true);

drop policy if exists cr_admin_update on public.consultation_requests;
create policy cr_admin_update on public.consultation_requests
  for update to authenticated using (true) with check (true);

-- الـbucket الخاص بالمرفقات: مش عام، حد ١٠ ميجا، وأنواع محددة.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('consult-uploads','consult-uploads', false, 10485760,
        array['image/jpeg','image/png','image/webp','image/heic','application/pdf'])
on conflict (id) do update
  set public = false,
      file_size_limit = 10485760,
      allowed_mime_types = array['image/jpeg','image/png','image/webp','image/heic','application/pdf'];

drop policy if exists cu_anon_insert on storage.objects;
create policy cu_anon_insert on storage.objects
  for insert to anon, authenticated
  with check (bucket_id = 'consult-uploads' and name like 'inbox/%');

drop policy if exists cu_admin_read on storage.objects;
create policy cu_admin_read on storage.objects
  for select to authenticated
  using (bucket_id = 'consult-uploads');

create or replace function public.submit_consultation(
  p_name text, p_phone text, p_location text, p_topic text, p_details text,
  p_contact_pref text, p_consent boolean, p_files jsonb default '[]'::jsonb,
  p_hp text default null
) returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_id uuid;
  v_files jsonb := coalesce(p_files, '[]'::jsonb);
  v_file jsonb;
begin
  if p_hp is not null and length(btrim(p_hp)) > 0 then
    return jsonb_build_object('ok', false, 'error', 'spam');
  end if;
  if p_consent is not true then
    return jsonb_build_object('ok', false, 'error', 'consent');
  end if;
  if p_name is null or length(btrim(p_name)) < 2 or length(p_name) > 80 then
    return jsonb_build_object('ok', false, 'error', 'name');
  end if;
  if p_phone is null or p_phone !~ '^01[0125][0-9]{8}$' then
    return jsonb_build_object('ok', false, 'error', 'phone');
  end if;
  if p_topic is null or length(btrim(p_topic)) < 2 or length(p_topic) > 80 then
    return jsonb_build_object('ok', false, 'error', 'topic');
  end if;
  if p_details is null or length(btrim(p_details)) < 10 or length(p_details) > 2000 then
    return jsonb_build_object('ok', false, 'error', 'details');
  end if;
  if jsonb_typeof(v_files) <> 'array' or jsonb_array_length(v_files) > 5 then
    return jsonb_build_object('ok', false, 'error', 'files');
  end if;
  for v_file in select * from jsonb_array_elements(v_files) loop
    if coalesce(v_file->>'path','') not like 'inbox/%' then
      return jsonb_build_object('ok', false, 'error', 'files');
    end if;
    if coalesce((v_file->>'size')::bigint, 0) > 10485760 then
      return jsonb_build_object('ok', false, 'error', 'size');
    end if;
  end loop;

  insert into public.consultation_requests
    (name, phone, location, subject, message, contact_pref, consent, files, status)
  values
    (btrim(p_name), btrim(p_phone), nullif(btrim(coalesce(p_location,'')),''),
     btrim(p_topic), btrim(p_details),
     coalesce(nullif(btrim(coalesce(p_contact_pref,'')),''), 'واتساب'),
     true, v_files, 'new')
  returning id into v_id;

  return jsonb_build_object('ok', true, 'id', v_id);
end $$;

revoke all on function public.submit_consultation(text,text,text,text,text,text,boolean,jsonb,text) from public;
grant execute on function public.submit_consultation(text,text,text,text,text,text,boolean,jsonb,text) to anon, authenticated;

commit;
