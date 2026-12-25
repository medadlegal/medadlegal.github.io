# medad-push — إشعار الحجز على تطبيق لوحة التحكم (Web Push)

الفكرة: المستشار عايز إشعار الحجز يوصله جوه تطبيق لوحة التحكم نفسه، مش على واتساب.
ده مسار **إضافي**: تنبيه الواتساب زي ما هو ومش بيتلمس.

```
زائر بيحجز (/book/)  ──RPC submit_booking──▶  جدول bookings
                                                  │
                                    trigger bookings_push_notify (pg_net)
                                                  ▼
                                   POST https://medad-push.elatsh.workers.dev/send
                                                  │  (يقرأ push_subscriptions)
                                                  ▼
                              تشفير aes128gcm + VAPID → خدمة Push بتاعة المتصفح
                                                  ▼
                                   service worker /admin/sw.js → إشعار
```

## المكوّنات

| المكوّن | المكان |
| --- | --- |
| الاشتراك + الزرار | `/admin/admin-push.js` (بيتحمّل في `/admin/` بس) |
| استقبال الإشعار | `/admin/sw.js` — حدث `push` و`notificationclick` |
| جدول الاشتراكات | `public.push_subscriptions` (RLS: الأدمن بس) — `sql/09-push.sql` |
| سرّ النداء | `public.push_config` (مفيش قراءة من anon) — `sql/09-push.sql` |
| التريجر | `sql/10-push-trigger.sql` (`pg_net`) |
| الإرسال | Cloudflare Worker `medad-push` — `_auto/push-worker/` |

## أسرار الـWorker

- `PUSH_KEY` — المفتاح المشترك اللي التريجر بيبعته في هيدر `x-medad-key`.
- `VAPID_PRIVATE_JWK` — المفتاح الخاص VAPID (JWK JSON). نسخة في الڤولت:
  «MEDAD push — VAPID private key (Worker medad-push)».
- `SB_SERVICE_KEY` — service role key بتاع Supabase (سيرفر بس).
- vars: `SB_URL`، `VAPID_SUBJECT`.

المفتاح **العام** VAPID مكتوب في `admin/admin-push.js` (مش سر).

## النشر

```bash
# من مجلد فيه worker.js وpushlib.js وmetadata.json (فيه الـbindings)
curl -X PUT "https://api.cloudflare.com/client/v4/accounts/<acc>/workers/scripts/medad-push" \
  -H "Authorization: Bearer <CF token>" \
  -F "metadata=@metadata.json;type=application/json" \
  -F "worker.js=@worker.js;type=application/javascript+module" \
  -F "pushlib.js=@pushlib.js;type=application/javascript+module"
```

## اختبار

```bash
curl -s https://medad-push.elatsh.workers.dev/                      # {"ok":true,...}
curl -s -X POST https://medad-push.elatsh.workers.dev/send -d '{}'  # 401 بدون المفتاح
```

الفحص الكامل: سجّل جهاز من `/admin/` (زرار «تشغيل إشعارات الحجز»)، بعدين اعمل حجز
تجريبي وامسحه. لو الإشعار مش واصل، بص على `last_error` في `push_subscriptions`
وعلى `net._http_response` في القاعدة.

## حدود معروفة

- الآيفون: لازم iOS 16.4+ والتطبيق مضاف للشاشة الرئيسية.
- الاشتراك مربوط بالمتصفح/الجهاز؛ إعادة التثبيت بتنشئ اشتراك جديد والقديم بيتشال
  أوتوماتيك لما خدمة الـPush ترجّع 404/410.
- مجاني بالكامل: Cloudflare Workers free tier + Supabase free tier، ومفيش أي خدمة Push مدفوعة.
