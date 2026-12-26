# المكتبات والأدوات التالتة في موقع مِداد

القايمة دي لكل حاجة من برّه شغالة جوه الموقع، مع الترخيص. كود صفحات الموقع وحاسباته (زي حاسبة الميراث وحاسبة المواعيد) مكتوب لمِداد للمحاماة ومش مبني على كود أي مكتبة تانية.

| الأداة | الإصدار | الترخيص | فين بتشتغل | ملاحظات |
| --- | --- | --- | --- | --- |
| Pagefind | 1.6.0 | MIT | البحث الداخلي، مجلد `/pagefind/` | نص الترخيص: Copyright 2022 Pagefind. بيتبني وقت النشر من `.github/workflows/search-index.yml`. القرار بشأنه لسه عند المستشار. |
| خط Cairo | — | SIL Open Font License 1.1 | `/assets/fonts/` مستضاف محليًا | عربي ولاتيني، أوزان 400/600/700. |
| خط IBM Plex Sans Arabic | — | SIL Open Font License 1.1 | `/assets/fonts/` مستضاف محليًا، وبعض الصفحات بتحمّله من Google Fonts | بديل عربي. |
| خط Inter | — | SIL Open Font License 1.1 | `/assets/fonts/` مستضاف محليًا | لاتيني. |
| خط Alexandria | — | SIL Open Font License 1.1 | Google Fonts CDN في بعض الصفحات | تحميل خارجي وقت الفتح. |
| Google Fonts | — | خدمة خارجية | `fonts.googleapis.com` | بتوصل الخطوط لبعض الصفحات. |
| مشغل يوتيوب | — | خدمة خارجية (شروط يوتيوب) | `youtube-nocookie.com` | بيتحمّل بس بعد ما القارئ يدوس تشغيل (Click-to-play). |
| Supabase | — | خدمة مستضافة (خطة Supabase) | REST من المتصفح | مفيش مكتبة JS متضمنة في الموقع؛ النداءات بـ fetch مباشرة. |

## أدوات مش منشورة

- **Falah** (`github.com/abdessamadbettal/Falah`، رخصة MIT): اتستخدمت كمرجع للمقارنة في اختبار حاسبة الميراث بس، على جهاز التطوير، ومش موجودة في الموقع ولا في الملفات المنشورة.

## كود مِداد

- `tools/inheritance/index.html` — محرك حاسبة الميراث مكتوب بالكامل لمِداد للمحاماة، وإشعار الحقوق في أول ملف الـ JS جوه الصفحة.

## Courtroom photograph (hero backdrop)

- **File:** `assets/hero-courtroom.webp` (1400x780, duotoned to the brand burgundy ramp, blurred, ~31 KB)
- **Original:** "Nuckolls County Courthouse courtroom 4" — Wikimedia Commons
  https://commons.wikimedia.org/wiki/File:Nuckolls_County_Courthouse_courtroom_4.JPG
- **Licence:** public domain (no attribution required; credited here anyway)
- **Changes:** cropped, desaturated, recoloured to a burgundy/gold ramp, blurred, recompressed.
