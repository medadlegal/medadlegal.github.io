/* ==========================================================================
   مِداد — لوحة التحكم: إشعارات الحجز (Web Push)
   - بيظهر شريط صغير تحت شريط التطبيق فيه زرار «تشغيل إشعارات الحجز».
   - الزرار بيطلب إذن الإشعارات، بيسجّل الجهاز في Web Push، وبيحفظ الاشتراك
     في Supabase (جدول push_subscriptions) عشان يفضل بعد إعادة التثبيت.
   - مفيش أي مفتاح سرّي هنا: المفتاح العام (VAPID) بس، والإرسال من الـWorker.
   - الملف ده بيتحمّل في /admin/ بس، مش في أي صفحة عامة.
   ========================================================================== */
(function () {
  "use strict";

  var VAPID_PUBLIC = "BCKBLh1KXa-Rw7Sc-0TvqVM7G1AgPId0dUf73TSqfbDR9Dsyj4RqIB2duDbtMxtd2ZlLfJ5zq9ajnVNsRXGPXVs";
  var SB_URL = "https://xwkyiuuxccdrnipveoto.supabase.co";
  var SB_KEY = "sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR";
  var TABLE = "/rest/v1/push_subscriptions";

  function b64uToU8(s) {
    var pad = s.replace(/-/g, "+").replace(/_/g, "/");
    while (pad.length % 4) pad += "=";
    var raw = atob(pad), out = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out;
  }
  function u8ToB64u(buf) {
    var b = new Uint8Array(buf), s = "";
    for (var i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
    return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function keyOf(sub) {
    try {
      var k = sub.getKey ? sub.getKey("p256dh") : null;
      var a = sub.getKey ? sub.getKey("auth") : null;
      return { p256dh: k ? u8ToB64u(k) : "", auth: a ? u8ToB64u(a) : "" };
    } catch (e) { return { p256dh: "", auth: "" }; }
  }

  function loggedIn() {
    try { return !!JSON.parse(localStorage.getItem("medad-sb-auth") || "null"); } catch (e) { return false; }
  }
  async function token() {
    if (typeof window.sbToken === "function") { try { return await window.sbToken(); } catch (e) {} }
    var a = null;
    try { a = JSON.parse(localStorage.getItem("medad-sb-auth") || "null"); } catch (e) {}
    return a && a.access ? a.access : null;
  }
  async function sb(path, opt) {
    var t = await token();
    if (!t) throw new Error("مش مسجّل دخول");
    opt = opt || {};
    var r = await fetch(SB_URL + path, {
      method: opt.method || "GET",
      headers: Object.assign({
        apikey: SB_KEY,
        Authorization: "Bearer " + t,
        "Content-Type": "application/json"
      }, opt.headers || {}),
      body: opt.body
    });
    if (!r.ok) throw new Error((await r.text()).slice(0, 180));
    var tx = await r.text();
    return tx ? JSON.parse(tx) : null;
  }

  function swReady() {
    if (!("serviceWorker" in navigator)) return Promise.reject(new Error("no-sw"));
    return navigator.serviceWorker.register("/admin/sw.js", { scope: "/admin/" })
      .then(function () { return navigator.serviceWorker.ready; });
  }
  function supported() {
    return ("serviceWorker" in navigator) && ("PushManager" in window) && ("Notification" in window);
  }
  function isIOS() {
    return /iPad|iPhone|iPod/.test(navigator.userAgent) ||
      (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  }
  function standalone() {
    return (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
      navigator.standalone === true;
  }

  /* ------------------------------------------------------------------ UI */
  var bar = null, busy = false;

  function css(el, o) { Object.keys(o).forEach(function (k) { el.style[k] = o[k]; }); }

  function mount() {
    if (bar && document.body.contains(bar)) return bar;
    var appbar = document.querySelector(".adm-appbar");
    if (!appbar) return null;
    bar = document.createElement("div");
    bar.id = "admPushBar";
    css(bar, {
      display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap",
      margin: "0 0 12px", padding: "10px 12px", borderRadius: "12px",
      border: "1px solid color-mix(in srgb, #B18A55 40%, transparent)",
      background: "color-mix(in srgb, #B18A55 8%, transparent)",
      fontFamily: "inherit", fontSize: ".86rem", lineHeight: "1.5"
    });
    appbar.parentNode.insertBefore(bar, appbar.nextSibling);
    return bar;
  }

  function btn(label, primary, onClick) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    css(b, {
      minHeight: "42px", padding: "8px 14px", borderRadius: "10px", cursor: "pointer",
      fontFamily: "inherit", fontSize: ".86rem", fontWeight: "700",
      border: "1px solid #B18A55",
      background: primary ? "#B18A55" : "transparent",
      color: primary ? "#241019" : "#B18A55"
    });
    b.addEventListener("click", onClick);
    return b;
  }

  /* الشريط فوق بيظهر بس لما الجهاز محتاج يتفعّل.
     لما الإشعارات شغالة، الشريط بيختفي خالص والتحكم بيفضل في تبويب «الإدارة». */
  function render(state, msg) {
    if (!mount()) return;
    if (!loggedIn()) { bar.style.display = "none"; quiet(""); return; }

    if (state === "on") {
      bar.style.display = "none";
      bar.innerHTML = "";
      quiet('<span>إشعارات الحجز شغالة على الجهاز ده ✓</span>');
      return;
    }

    bar.style.display = "flex";
    bar.innerHTML = "";
    var text = document.createElement("div");
    css(text, { flex: "1 1 190px", minWidth: "0" });
    text.innerHTML = msg;
    bar.appendChild(text);
    if (state === "can") {
      bar.appendChild(btn("تشغيل إشعارات الحجز", true, function () { toggle(true); }));
      quiet('<span>الإشعارات مش مفعّلة على الجهاز ده.</span>');
    } else {
      quiet('<span>' + msg + '</span>');
    }
  }

  /* بطاقة صغيرة في تبويب «الإدارة»: الحالة + زرار التشغيل/الإيقاف */
  function quiet(html) {
    var host = document.getElementById("admPushQuiet");
    if (!host) return;
    var st = state.last;
    var action = "";
    if (st === "on") action = '<button type="button" data-push-toggle="off">إيقاف الإشعارات</button>';
    else if (st === "can") action = '<button type="button" data-push-toggle="on">تشغيل إشعارات الحجز</button>';
    host.innerHTML = html + (action ? ' <span style="display:inline-block">' + action + "</span>" : "");
    var b = host.querySelector("button[data-push-toggle]");
    if (b) {
      css(b, {
        minHeight: "38px", padding: "6px 14px", borderRadius: "10px", cursor: "pointer",
        fontFamily: "inherit", fontSize: ".82rem", fontWeight: "700",
        border: "1px solid #B18A55", background: "transparent", color: "#B18A55"
      });
      b.addEventListener("click", function () { toggle(b.getAttribute("data-push-toggle") === "on"); });
    }
  }

  async function state() {
    if (!supported()) {
      return { s: "no", msg: isIOS() && !standalone()
        ? "على الآيفون لازم تضيف التطبيق للشاشة الرئيسية الأول، وبعدها الإشعارات تشتغل."
        : "المتصفح ده مش بيدعم إشعارات الويب." };
    }
    if (isIOS() && !standalone()) {
      return { s: "no", msg: "على الآيفون: اضغط مشاركة ← «إضافة إلى الشاشة الرئيسية»، وبعدها افتح التطبيق من الأيقونة وشغّل الإشعارات." };
    }
    var reg;
    try { reg = await swReady(); } catch (e) { return { s: "no", msg: "تعذّر تشغيل خدمة التطبيق. اقفل الصفحة وافتحها تاني." }; }
    var sub = null;
    try { sub = await reg.pushManager.getSubscription(); } catch (e) {}
    if (Notification.permission === "denied") {
      return { s: "no", msg: "الإشعارات مرفوضة لهذا التطبيق من إعدادات الموبايل. فعّلها من إعدادات الموقع في المتصفح." };
    }
    if (sub && Notification.permission === "granted") {
      return { s: "on", msg: "إشعارات الحجز شغالة على الجهاز ده ✓", sub: sub };
    }
    return { s: "can", msg: "تشغيل إشعارات الحجز: هيوصلك إشعار على الموبايل أول ما يجي حجز جديد." };
  }

  var lastState = null, lastMsg = "", moTimer = null;

  async function refresh() {
    var st = await state();
    lastState = st.s;
    lastMsg = st.msg;
    state.last = st.s;
    render(st.s, st.msg);
  }

  /* اللوحة بتعيد رسم نفسها كتير؛ نعيد رسم الشريط/البطاقة من آخر حالة معروفة
     من غير أي طلب شبكة، عشان البطاقة ما تفضلش «جارٍ التحقق…» */
  function repaintSoon() {
    clearTimeout(moTimer);
    moTimer = setTimeout(function () {
      if (lastState) render(lastState, lastMsg);
    }, 250);
  }
  try {
    var root = document.getElementById("admRoot") || document.body;
    new MutationObserver(repaintSoon).observe(root, { childList: true, subtree: true });
  } catch (e) {}

  async function toggle(on) {
    if (busy) return;
    busy = true;
    try {
      if (on) {
        var perm = await Notification.requestPermission();
        if (perm !== "granted") { busy = false; return refresh(); }
        var reg = await swReady();
        var sub = await reg.pushManager.getSubscription();
        if (!sub) {
          sub = await reg.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: b64uToU8(VAPID_PUBLIC)
          });
        }
        var k = keyOf(sub);
        await sb(TABLE + "?on_conflict=endpoint", {
          method: "POST",
          headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
          body: JSON.stringify({
            endpoint: sub.endpoint,
            p256dh: k.p256dh,
            auth: k.auth,
            ua: navigator.userAgent.slice(0, 300)
          })
        });
        render("on", "تم. إشعارات الحجز شغالة على الجهاز ده ✓");
      } else {
        var r2 = await swReady();
        var s2 = await r2.pushManager.getSubscription();
        if (s2) {
          try {
            await sb(TABLE + "?endpoint=eq." + encodeURIComponent(s2.endpoint), { method: "DELETE" });
          } catch (e) {}
          await s2.unsubscribe();
        }
        render("can", "الإشعارات متوقفة على الجهاز ده.");
      }
    } catch (e) {
      render("can", "تعذّر تشغيل الإشعارات: " + String((e && e.message) || e).slice(0, 120));
    }
    busy = false;
    setTimeout(refresh, 500);
  }

  /* الشريط بيتبني بعد ما لوحة التحكم ترسم، وبيتحدّث لو المستخدم سجّل خروج/دخول */
  var tries = 0;
  var timer = setInterval(function () {
    tries++;
    if (document.querySelector(".adm-appbar")) {
      clearInterval(timer);
      refresh();
      setInterval(refresh, 15000);
    } else if (tries > 60) {
      clearInterval(timer);
    }
  }, 400);
  document.addEventListener("click", function () { setTimeout(refresh, 600); });
})();
