-- ============================================================
--  مِداد — سياسة الاحتفاظ بمرفقات طلبات الاستشارة
--  القرار: مرفقات الطلب تتمسح بعد شهر من **قفل الطلب** (closed_at)،
--  مش من تاريخ وصوله. نص الطلب يفضل. كل حذف يتسجل في storage_cleanup_log.
--  الحذف نفسه بيتم من اللوحة عن طريق Storage API (القاعدة بتمنع
--  الحذف المباشر من storage.objects)، والوظيفة دي بتحدد المستحق بس.
--  آمن للتشغيل أكتر من مرة. مفيش أي حذف هنا.
-- ============================================================
-- نسخة محدثة: status='case' محمي نهائيًا من المسح
begin;

alter table public.consultation_requests
  add column if not exists closed_at timestamptz;

-- القفل بيبدأ لحظة ما الحالة تبقى closed، وبيتلغي لو الطلب اتفتح تاني
create or replace function public.consult_set_closed_at()
returns trigger language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if new.status = 'closed' and (old.status is distinct from 'closed') then
    new.closed_at := now();
  elsif new.status is distinct from 'closed' then
    new.closed_at := null;
  end if;
  return new;
end $$;
revoke all on function public.consult_set_closed_at() from public;

drop trigger if exists consultation_closed_at on public.consultation_requests;
create trigger consultation_closed_at before update on public.consultation_requests
  for each row execute function public.consult_set_closed_at();

insert into public.consult_storage_config (key, value) values ('retention_days','30')
on conflict (key) do nothing;
insert into public.consult_storage_config (key, value) values ('retention_enabled','0')
on conflict (key) do nothing;

-- معاينة: إيه اللي مستحق للمسح دلوقتي، وإيه اللي جاي
create or replace function public.consult_retention_preview()
returns jsonb language sql security definer set search_path = public, pg_temp as $$
  with cfg as (
    select coalesce((select value from public.consult_storage_config where key='retention_days'),'30')::int as days
  ), due as (
    select r.id, r.name, r.closed_at,
           (r.closed_at + (cfg.days || ' days')::interval) as due_at,
           coalesce(jsonb_array_length(r.files),0) as n_files,
           coalesce((select sum((f->>'size')::bigint) from jsonb_array_elements(r.files) f),0) as bytes
    from public.consultation_requests r, cfg
    where r.status = 'closed' and r.closed_at is not null and jsonb_array_length(coalesce(r.files,'[]'::jsonb)) > 0
  )
  select jsonb_build_object(
    'days', (select days from cfg),
    'closed_with_files', (select count(*) from due),
    'due_now', (select count(*) from due where due_at <= now()),
    'due_files', (select coalesce(sum(n_files),0) from due where due_at <= now()),
    'due_bytes', (select coalesce(sum(bytes),0) from due where due_at <= now()),
    'upcoming', (select coalesce(jsonb_agg(jsonb_build_object('request',id,'name',name,'closed_at',closed_at,'due_at',due_at,'files',n_files,'bytes',bytes) order by due_at),'[]'::jsonb) from due where due_at > now()),
    'due_list', (select coalesce(jsonb_agg(jsonb_build_object('request',id,'name',name,'due_at',due_at,'files',n_files,'bytes',bytes) order by due_at),'[]'::jsonb) from due where due_at <= now()),
    'enabled', (select value from public.consult_storage_config where key='retention_enabled')
  );
$$;
revoke all on function public.consult_retention_preview() from public;
grant execute on function public.consult_retention_preview() to authenticated;

commit;
