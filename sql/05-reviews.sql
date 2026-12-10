-- 05-reviews.sql — التقييم الرقمي لآراء العملاء
-- 10 ديسمبر 2026
--
-- الغرض: صفحة «آراء عملائنا وتقييماتهم» بتحسب متوسط التقييم من أرقام حقيقية
-- كتبها المكتب بنفسه من لوحة التحكم، مش من أرقام مزروعة في الكود.
--
-- آمن: بيضيف أعمدة بس، ما بيغيّرش ولا بيحذف أي عمود أو صف، وينفع يتنفّذ
-- أكتر من مرة. نفّذه مرة واحدة من Supabase → SQL Editor.
--
-- بعد التنفيذ: لوحة التحكم (/app.html → آراء العملاء) هيظهر فيها اختيار
-- «التقييم من 5» مع كل رأي جديد. لو العمود لسه مش موجود، الحفظ بيكمل من
-- غير تقييم بدل ما يفشل.

alter table public.testimonials add column if not exists rating smallint;
alter table public.testimonials add column if not exists source_ar text not null default '';

do $$
begin
  alter table public.testimonials
    add constraint testimonials_rating_range
    check (rating is null or (rating between 1 and 5));
exception
  when duplicate_object then null;
end $$;

comment on column public.testimonials.rating is
  'تقييم صاحب الرأي من 5. NULL = رأي من غير رقم، ومش بيدخل في حساب المتوسط.';
comment on column public.testimonials.source_ar is
  'مصدر الرأي للتوثيق الداخلي (واتساب، جوجل، مقابلة…). مش بيظهر للزائر.';

-- فحص بعد التنفيذ: عدد الآراء المعتمدة، وعدد اللي منها بتقييم رقمي، والمتوسط.
select count(*) filter (where visible)                as published_reviews,
       count(rating) filter (where visible)           as with_rating,
       round(avg(rating) filter (where visible), 2)   as average_rating
from public.testimonials;

-- ملاحظة عن الـ RLS: القراءة العامة بقت مقصورة على الصفوف المعتمدة (visible)
-- زي ما هي. ما فيش سياسة إدخال عامة: الآراء بتتضاف من لوحة التحكم بس،
-- بعد التحقق من صاحبها وموافقته على النشر.
