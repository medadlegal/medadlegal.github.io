# مصفوفة الصلاحيات — مِداد (٢٤ ديسمبر ٢٠٢٦)

المالك الوحيد: **المستشار** (المستخدم `mahmoud2014hesham@gmail.com`).
تعريف الأدمن في القاعدة: `app_config.admin_uid = auth.uid()` عن طريق `is_admin()`.
مفيش دور تاني دلوقتي، والتسجيل الذاتي مقفول (`disable_signup = true`).

| الجدول | الزائر (anon) | المستخدم المسجّل (غير الأدمن) | الأدمن (المالك) |
| --- | --- | --- | --- |
| `articles` | قراءة **المنشور وغير المؤرشف** بس | لا شيء | كل شيء |
| `article_revisions` | لا شيء | لا شيء | كل شيء |
| `library_files` | قراءة المنشور بس | لا شيء | كل شيء |
| `site_blocks` | قراءة **الظاهر** بس | لا شيء | كل شيء |
| `site_block_versions` | لا شيء | لا شيء | كل شيء |
| `site_settings` | قراءة `is_public` بس | لا شيء | كل شيء |
| `contact_links` | قراءة المنشور بس | لا شيء | كل شيء |
| `faqs` `legal_areas` `pages` `page_sections` `services` `testimonials` `menus` `lawyer` `consult_types` `availability_hours` `availability_blocks` `reels_config` `home_sections` `home_items` | قراءة بس | لا شيء | كل شيء |
| `consultation_requests` | **إدخال بس** وبشرط `consent = true` | لا شيء | قراءة/تعديل |
| `contact_messages` | **إدخال بس** وبشرط `consent = true` | لا شيء | قراءة/تعديل |
| `bookings` | لا شيء | لا شيء | كل شيء |
| `visit_events` `visitor_stats` `visits_monthly` | لا شيء | لا شيء | قراءة/تعديل |
| `auto_topics` `auto_jobs` `auto_assets` `auto_reviews` `auto_publications` `auto_settings` | لا شيء | لا شيء | كل شيء |
| `topic_approvals` `topic_log` `topic_proposals` `needs_facts` | لا شيء | لا شيء | حسب الـpolicies الحالية |
| `profiles` | لا شيء | قراءة ملفه بس (`auth.uid() = user_id`)، **وممنوع يغيّر `role`** (trigger) | كل شيء |
| `app_config` (فيه `admin_uid`) | لا شيء | لا شيء | من SQL/service_role بس — مفيش policy على الجدول بقصد |
| `audit_log` | لا شيء | لا شيء | كل شيء |

## الحماية على مستويين

1. **GRANT على الجدول**: الجداول الحساسة (`bookings`, `visit_events`, `visitor_stats`,
   `auto_*`, `article_revisions`, `app_config`, `profiles`) مفيش عليها أي grant للزائر،
   فـPostgres بيرفض الطلب **قبل** ما RLS تشتغل (الرد: `42501 permission denied`).
2. **RLS policy**: بتحدد الصفوف. كل الجداول (`rowsecurity = true`).

## منع تصعيد الصلاحيات

- التسجيل مقفول؛ مفيش أي واجهة بترقّي حد.
- `profiles.role` مش مستخدم في `is_admin()` أصلًا (التحقق من `app_config.admin_uid`).
- تريجر `profiles_guard_role_trg` بيرفض أي تغيير في `role` من غير الأدمن.
- `app_config` مفيهوش policy → مفيش طريق من الواجهة لتغيير `admin_uid`.

## مفاتيح

- في كود الموقع المنشور: **صفر** `service_role` و**صفر** توكن (`eyJ…`). الموجود
  الـanon publishable key بس (عام ومقصود).
- `service_role` مش مستخدم في أي حاجة بتشتغل من المتصفح.
- الـWorker `medad-publish` شايل توكن GitHub كـsecret، ومش بيتعرض للمتصفح.
- مفاتيح VAPID (إشعارات Web Push) لما تتبني هتكون في Edge Function secrets.

## الملف

`sql/08-security-rls.sql` — idempotent، بيتنفذ بعد نسخة احتياطية.
