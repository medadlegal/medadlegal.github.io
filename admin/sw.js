/* ==========================================================================
   مِداد — لوحة التحكم: Service Worker مقتصر على /admin/ فقط
   - مبيتعاملش مع أي طلب خارج /admin/ (صفحات الموقع العامة زي ما هي)
   - network-first: أي تعديل بيظهر فورًا، والكاش للطوارئ بس
   ========================================================================== */
const CACHE = "medad-admin-v1";
const SHELL = [
  "/admin/",
  "/admin/admin-mobile.css",
  "/admin/admin-mobile.js",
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
