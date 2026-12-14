# متجر تطبيقات مِداد — MEDAD Apps

موقع ستاتيك عربي (RTL) بيعرض تطبيقاتنا وبيوزّعها: صفحة لكل تطبيق، ملف إصدار `version.json`،
ولينك تنزيل مباشر لملف APK منشور على GitHub Releases.

- المتجر: <https://medadlegal.github.io/apps/>
- الاستضافة: GitHub Pages — مجلد `/apps/` جوه ريبو `medadlegal.github.io`
- الهوية: عنابي `#321923` · ذهبي `#B18A55` · عاجي `#FBF6EC` · خط Cairo

## الهيكل

```
index.html                     الصفحة الرئيسية (شبكة التطبيقات)
version.json                   فهرس كل التطبيقات (للتحديث الذاتي)
404.html
assets/style.css               التنسيق كله
assets/logo.svg                شعار مِداد
assets/icons/                  أيقونات التطبيقات
<app-id>/index.html              صفحة التطبيق
<app-id>/version.json            ملف إصدار التطبيق
```

## إضافة تطبيق جديد

1. اعمل مجلد `<app-id>/` فيه `index.html` و`version.json` على نفس شكل الموجود.
2. ارفع ملف التطبيق على GitHub Releases بوسم الإصدار (`v0.2.1` مثلًا).
3. املأ `version.json`: الإصدار، لينك الملف، الحجم بالبايت، وبصمة `sha256sum` للملف.
4. ضيف كارت التطبيق في `index.html` وسطر في `version.json` الرئيسي.

## شكل ملف الإصدار

```json
{
  "app": "medad-office",
  "version": "0.2.1",
  "released_at": "2026-12-14T17:32:14Z",
  "apk": {
    "url": "https://github.com/mahmoud2014hesham/medad-apps/releases/download/v0.2.1/app-release.apk",
    "size": 71768546,
    "sha256": "8bbfc06e5480d093624dd32bd71e2649581feedb7b09e9d8b80377aba15caa04"
  }
}
```

التطبيق بيقرأ الملف، يقارن `version` بإصداره، ولو مختلف ينزّل من `url` ويتحقق من `sha256` قبل التثبيت.

## قواعد

- مفيش أي بيانات شخصية على الموقع (لا أسماء، لا أرقام، لا عناوين).
- مفيش لينك تنزيل من غير ملف حقيقي متحقَّق منه بالحجم والبصمة.
- التطبيقات اللي لسه ما نزلتش بتظهر بحالة «قريبًا» من غير زر تنزيل فعّال.
