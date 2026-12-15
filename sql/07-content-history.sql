-- ============================================================
-- 07) سجل نسخ محتوى الصفحات (تراجع)
--     كل تعديل على site_blocks بيتحفظ منه نسخة قديمة قبل التغيير،
--     فتقدر ترجع لأي تعديل بالغلط بزرار واحد من اللوحة.
--     آمن يتنفذ أكتر من مرة.
-- ============================================================
begin;

create table if not exists public.site_block_versions (
  id        bigserial primary key,
  block_id  uuid,
  page      text not null,
  key       text not null,
  value_ar  text not null default '',
  text_ar   text not null default '',
  visible   boolean not null default true,
  saved_at  timestamptz not null default now(),
  saved_by  uuid
);

create index if not exists site_block_versions_lookup_idx
  on public.site_block_versions (page, key, saved_at desc);

alter table public.site_block_versions enable row level security;

drop policy if exists site_block_versions_admin_read on public.site_block_versions;
create policy site_block_versions_admin_read on public.site_block_versions
  for select to authenticated using (is_admin());

revoke all on public.site_block_versions from anon;
grant select on public.site_block_versions to authenticated;
grant usage, select on sequence public.site_block_versions_id_seq to authenticated;

-- النسخة القديمة بتتسجل تلقائيًا مهما كان مصدر التعديل (اللوحة أو محرر الجداول)
create or replace function public.site_block_snapshot()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if old.value_ar is not distinct from new.value_ar
     and old.text_ar is not distinct from new.text_ar
     and old.visible is not distinct from new.visible then
    return new;
  end if;
  insert into public.site_block_versions(block_id, page, key, value_ar, text_ar, visible, saved_by)
  values (old.id, old.page, old.key, old.value_ar, old.text_ar, old.visible, auth.uid());
  -- آخر ١٠ نسخ لكل بلوك بس
  delete from public.site_block_versions v
   where v.page = old.page and v.key = old.key
     and v.id not in (select id from public.site_block_versions
                       where page = old.page and key = old.key
                       order by saved_at desc, id desc limit 10);
  return new;
end $$;

drop trigger if exists site_blocks_snapshot on public.site_blocks;
create trigger site_blocks_snapshot
  after update on public.site_blocks
  for each row execute function public.site_block_snapshot();

commit;
