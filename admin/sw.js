/* ==========================================================================
   مِداد — لوحة التحكم: Service Worker مقتصر على /admin/ فقط
   - مبيتعاملش مع أي طلب خارج /admin/ (صفحات الموقع العامة زي ما هي)
   - network-first: أي تعديل بيظهر فورًا، والكاش للطوارئ بس
   ========================================================================== */
const CACHE = "medad-admin-v7";
const SHELL = [
  "/admin/",
  "/admin/admin-mobile.css",
  "/admin/admin-mobile.js",
  "/admin/rich-editor.css?v=3",
  "/admin/rich-editor.js?v=2",
  "/admin/vendor/medad-docx.js?v=2",
  "/admin/manifest.webmanifest",
  "/admin/icon-192.png",
  "/admin/icon-512.png"
];

self.addEventListener("install", function (e) {
  e.waitUntil(
    caches.open(CACHE)
      .then(function (c) { return c.addAll(SHELL); })
      .then(function () { return self.skipWaiting(); })
      .catch(function () { return self.skipWaiting(); })
  );
});

self.addEventListener("activate", function (e) {
  e.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.filter(function (k) { return k !== CACHE; })
          .map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url;
  try { url = new URL(req.url); } catch (err) { return; }
  // خارج نطاق الأدمن أو على دومين تاني (Supabase مثلًا): مفيش تدخل
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf("/admin/") !== 0) return;

  e.respondWith(networkFirst(req));
});

async function networkFirst(req) {
  const cache = await caches.open(CACHE);
  try {
    const res = await fetch(req, { cache: "no-store" });
    if (res && res.ok && res.type === "basic") {
      cache.put(req, res.clone()).catch(function () {});
    }
    return res;
  } catch (err) {
    const hit = await cache.match(req, { ignoreSearch: true });
    if (hit) return hit;
    if (req.mode === "navigate") {
      const shell = await cache.match("/admin/");
      if (shell) return shell;
    }
    throw err;
  }
}

/* ==========================================================================
   Web Push: إشعار حجز جديد بيوصل من السيرفر (VAPID) والتطبيق مقفول.
   الاشتراك بيتسجّل من زرار «تشغيل إشعارات الحجز» في admin-push.js.
   ========================================================================== */
self.addEventListener("push", function (event) {
  var data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch (e) {
    try { data = { body: event.data ? event.data.text() : "" }; } catch (e2) { data = {}; }
  }
  var title = data.title || "حجز جديد على مِداد";
  var opts = {
    body: data.body || "وصل طلب حجز جديد على الموقع.",
    icon: "/admin/icon-192.png",
    badge: "/admin/badge-96.png",
    dir: "rtl",
    lang: "ar",
    tag: data.tag || "medad-booking",
    renotify: true,
    requireInteraction: false,
    data: { url: data.url || "/admin/#/admin", at: Date.now() },
    vibrate: [90, 60, 90]
  };
  event.waitUntil(self.registration.showNotification(title, opts));
});

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  var target = (event.notification.data && event.notification.data.url) || "/admin/#/admin";
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (list) {
      for (var i = 0; i < list.length; i++) {
        var c = list[i];
        if (c.url.indexOf("/admin/") !== -1) {
          try { c.navigate(target); } catch (e) {}
          return c.focus();
        }
      }
      if (self.clients.openWindow) return self.clients.openWindow(target);
    })
  );
});
