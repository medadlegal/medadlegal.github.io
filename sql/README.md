# ترتيب تشغيل SQL (يتنفذ يدويًا من Supabase → SQL Editor)

1. خد نسخة احتياطية JSON للجداول (من لوحة التحكم: تصدير) قبل أي حاجة.
2. شغّل `01-hardening.sql` كله مرة واحدة. لو فيه أعمدة ناقصة هيقف برسالة تقول إيه الناقص، من غير أي تعديل.
3. فورًا بعده شغّل السطر الوحيد: `update public.app_config set value = '<UUID>' where key = 'admin_uid';`
   (الـ UUID من Authentication → Users). ما تحطوش في ملف داخل git.
4. شغّل `02-verify.sql` (كله بينتهي بـ rollback) وقارن النتائج بالتعليقات.
5. بعدها فقط انشر app.html الجديد.
