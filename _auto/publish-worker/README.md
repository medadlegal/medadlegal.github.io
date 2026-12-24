# medad-publish — تشغيل النشر فورًا بعد الحفظ من الموبايل

مشكلة: صفحات المقالات ستاتيك على GitHub Pages، وتوليدها بيحصل في GitHub Actions.
جدولة Actions على الحساب المجاني بتتأخر (المقاس فعليًا: ٤٥–٦٠ دقيقة)، فالمقال
اللي بيتكتب من الموبايل كان بيتأخر قبل ما يبان.

الحل: Worker صغير على Cloudflare (مجاني) بيستقبل طلب من اللوحة بعد النشر،
ويثبت إن الطلب من الأدمن، وبعدها بيعمل كوميت لملف واحد
`_auto/publish-trigger.txt`. الكوميت ده بيشغّل `publish-articles.yml` فورًا.

```
اللوحة (متصفح الأدمن)  ──POST + جلسة Supabase──▶  medad-publish (Worker)
                                                     │
                                     GitHub Contents API (توكن في secret)
                                                     ▼
                              كوميت _auto/publish-trigger.txt
                                                     ▼
                        publish-articles.yml → صفحة المقال على الموقع
```

## الأمان

- **مفيش أي مفتاح في كود الموقع.** توكن GitHub موجود كـsecret في الـWorker بس
  (`GH_TOKEN`). اللوحة بتبعت جلسة الأدمن بتاعة Supabase (توكن قصير العمر).
- الـWorker بيتحقق من التوكن عند Supabase (`/auth/v1/user`) وبعدها يقبل لو
  الإيميل هو إيميل الأدمن أو لو `is_admin()` في القاعدة رجعت `true`.
- CORS مقفول على `https://medadlegal.github.io`.
- الـWorker بيعمل حاجة واحدة بس: تعديل الملف ده. مش قادر يقرأ أو يغيّر أي حاجة
  تانية في الريبو.
- **لو الـWorker وقع:** النشر بيكمل عادي بالجدولة، بس أبطأ.

## الملفات

- `worker.js` — كود الـWorker (ES module).
- النشر: `PUT /accounts/<account_id>/workers/scripts/medad-publish` (multipart،
  `metadata.json` فيه `main_module` والمتغيرات)، بعدها
  `PUT .../secrets` لـ`GH_TOKEN`، وبعدها `POST .../subdomain {"enabled":true}`.
- العنوان: https://medad-publish.elatsh.workers.dev/

## اختبار سريع

```bash
curl -s https://medad-publish.elatsh.workers.dev/                  # {"ok":true,...}
curl -s -o /dev/null -w "%{http_code}\n" -X POST \
  https://medad-publish.elatsh.workers.dev/ -H "Origin: https://medadlegal.github.io"   # 401 بدون توكن
```
