-- 06-review-submissions.sql — استقبال آراء الزوار مع مراجعة قبل النشر
-- 10 ديسمبر 2026
--
-- الغرض: الزائر يكتب رأيه من صفحة «آراء العملاء» (اسم + صفة اختيارية + النص +
-- تقييم من 5). الرأي بيتحفظ مخفي (visible = false) وما بيظهرش على الموقع خالص
-- لحد ما المكتب يعتمده من لوحة التحكم.
--
-- الفكرة الأمنية: مفيش أي صلاحية إدخال (INSERT) للزائر على الجدول نفسه.
-- الزائر بينادي دالة واحدة بس، public.submit_review، والدالة هي اللي بتكتب
-- الصف، وهي اللي بتحط visible = false بنفسها. يعني الزائر مش قادر يبعت
-- visible = true ولو عدّل الطلب من المتصفح. القراءة العامة لسه مقصورة على
-- الصفوف المعتمدة (سياسة testimonials_public_read اللي بتشترط visible).
-- مفيش تحديث ولا حذف ولا قراءة للآراء المستنية للزائر.
--
-- آمن: بيضيف دالة وجرانتس بس، وما بيلمسش أي صف موجود. ينفع يتنفّذ أكتر من مرة.
-- نفّذه مرة واحدة من Supabase → SQL Editor (بعد 05-reviews.sql).
--
-- الحمايات ضد التكرار والإساءة (كلها سيرفر-سايد، من غير أي خدمة مدفوعة):
--   1. حد أقصى لطول الاسم (60 حرف) والصفة (80) والنص (1200 حرف)، وحد أدنى
--      للنص (20 حرف) عشان يمنع الرسايل الفاضية.
--   2. التقييم لازم يكون من 1 لـ 5 أو فاضي.
--   3. سقف عام: 20 إرسال في الساعة على مستوى الموقع كله.
--   4. سقف للطابور: لو فيه 25 رأي مستني المراجعة، الإرسال بيقف لحد ما المكتب
--      يراجع. ده اللي بيمنع إن حد يغرق اللوحة بآلاف الصفوف.
--   5. على الصفحة نفسها: حقل مصيدة للبوتات (honeypot) مخفي، وفاصل دقيقتين
--      بين كل إرسال والتاني من نفس المتصفح، وحد 5 إرسالات في اليوم.
--
-- فحص بعد التنفيذ: لازم ترجع صف واحد فيه enabled = true.

-- احتياطي: لو 05-reviews.sql لسه ما اتنفّذش، الأعمدة دي بتتضاف هنا.
alter table public.testimonials add column if not exists rating smallint;
alter table public.testimonials add column if not exists source_ar text not null default '';

create or replace function public.submit_review(
  p_name   text,
  p_role   text default '',
  p_quote  text default '',
  p_rating integer default null
) returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  v_name   text := btrim(coalesce(p_name, ''));
  v_role   text := btrim(coalesce(p_role, ''));
  v_quote  text := btrim(coalesce(p_quote, ''));
  v_pending integer;
  v_last_hour integer;
begin
  -- 1) التحقق من الشكل
  if char_length(v_name) < 2 or char_length(v_name) > 60 then
    raise exception 'الاسم لازم يكون من 2 لـ 60 حرف.'
      using errcode = '22023';
  end if;
  if char_length(v_role) > 80 then
    raise exception 'الصفة طويلة أوي، خليها أقل من 80 حرف.'
      using errcode = '22023';
  end if;
  if char_length(v_quote) < 20 then
    raise exception 'اكتب رأيك في 20 حرف على الأقل.'
      using errcode = '22023';
  end if;
  if char_length(v_quote) > 1200 then
    raise exception 'الرأي طويل أوي، خليه أقل من 1200 حرف.'
      using errcode = '22023';
  end if;
  if p_rating is not null and (p_rating < 1 or p_rating > 5) then
    raise exception 'التقييم لازم يكون من 1 لـ 5.'
      using errcode = '22023';
  end if;

  -- 2) سقف الطابور: ما نسمحش للآراء المستنية تكتر عن 25
  select count(*) into v_pending
    from public.testimonials
   where visible = false;
  if v_pending >= 25 then
    raise exception 'استقبال الآراء متوقف مؤقتًا لحد ما المكتب يراجع اللي وصل. جرّب تاني بعدين أو ابعت رأيك على واتساب.'
      using errcode = '53400';
  end if;

  -- 3) سقف عام: 20 إرسال في الساعة على مستوى الموقع
  select count(*) into v_last_hour
    from public.testimonials
   where created_at > now() - interval '1 hour';
  if v_last_hour >= 20 then
    raise exception 'وصلنا عدد كبير من الآراء في وقت قصير. جرّب تاني بعد شوية.'
      using errcode = '53400';
  end if;

  -- 4) الإدخال: visible = false ثابتة هنا، ومش جاية من الزائر
  insert into public.testimonials
    (name_ar, role_ar, quote_ar, image_url, sort_order, visible, source_ar, rating)
  values
    (v_name, v_role, v_quote, '', 0, false, 'نموذج الموقع', p_rating);

  return jsonb_build_object('ok', true);
end $$;

comment on function public.submit_review(text, text, text, integer) is
  'استقبال رأي زائر: بيتحقق من الأطوال والتقييم، ويحفظ الصف مخفي (visible = false) لحد اعتماد المكتب. الزائر مالوش صلاحية إدخال مباشرة على الجدول.';

-- الزائر (anon) والمستخدم المسجّل ينفّذوا الدالة بس. مفيش أي صلاحية تانية.
revoke all on function public.submit_review(text, text, text, integer) from public;
grant execute on function public.submit_review(text, text, text, integer) to anon, authenticated;

-- تأكيد: الدالة موجودة، والأونيمي مش قادر يكتب في الجدول مباشرة.
select exists (
         select 1 from pg_proc p
           join pg_namespace n on n.oid = p.pronamespace
          where n.nspname = 'public' and p.proname = 'submit_review'
       ) as submit_review_exists,
       (select count(*) from public.testimonials where visible = false) as pending_reviews,
       has_table_privilege('anon', 'public.testimonials', 'INSERT')        as anon_can_insert_directly,
       has_function_privilege('anon', 'public.submit_review(text,text,text,integer)', 'EXECUTE') as anon_can_submit;
