# مِداد للمحاماة | MEDAD

موقع عربي RTL ثابت (HTML/CSS/JS) على GitHub Pages: https://medadlegal.github.io/
لوحة التحكم `app.html` على Supabase (قاعدة بيانات + Auth + Storage + Edge Function `record-visit`).

## هيكل الملفات
- `index.html` الرئيسية، `founder/` المؤسس، `legal/<مجال>/` صفحات مجالات العمل، `articles/<slug>/` المقالات
- `videos/ library/ partnership/ about/ contact/` صفحات مستقلة، `privacy.html`، `404.html`
- `assets/` ستايل وسكربتات مشتركة (`medad-bar.*` شريط التواصل الثابت، `medad-drawer.*` القائمة)
- `_cms/` توليد صفحات المقالات من Supabase (`build_articles.py` + قالب `article.html` + `seo_post.py`)
- `_cms/thumb/template.html` قالب الصورة المصغرة 1280x720
- `scripts/check-site.py` فحص الروابط المكسورة والصور من غير alt
- `sql/` ملفات Supabase (تتنفذ يدويًا، شوف `sql/README.md`)
- `.github/workflows/publish-articles.yml` بيحدّث صفحات المقالات كل 15 دقيقة (وبيبقي مشروع Supabase صاحي)

## إزاي أضيف مقال
أضفه من لوحة التحكم (منشور). الـ workflow يولّد الصفحة. صفحة جديدة محتاجة مجلد `articles/<slug>/index.html` موجود الأول (الـ workflow ما بيعملش مجلدات جديدة)، وبعدها تتحدّث لوحدها.

## إزاي أنشر
GitHub Pages بينشر من `main`. اشتغل على branch، افتح PR، وادمج بعد المراجعة. تأكد بعدها إن الصفحة الرئيسية و`/founder/` بتفتح.

## إزاي أرجّع نسخة
من GitHub: افتح الـ commit السابق واعمل `Revert`. لبيانات Supabase: استورد ملف JSON الاحتياطي من لوحة التحكم (بعد ما نضيف التصدير في المرحلة 3).

## فحص قبل الدمج
`python3 scripts/check-site.py` يطبع الروابط المكسورة والصور من غير alt.
