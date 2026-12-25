/* ==========================================================================
   مِداد — لوحة التحكم: بحث واحد في التطبيق
   - خانة بحث فوق: بتلاقي الحجوزات (اسم/موبايل/تاريخ)، المقالات (عنوان)،
     طلبات ورسائل التواصل (اسم/رقم/نص)، والملفات (عنوان).
   - عربي وإنجليزي، وبيتجاهل التشكيل وصور الهمزة (أ إ آ ← ا) والتاء المربوطة.
   - مفيش استعلام لكل حرف: البيانات بتتحمّل مرة واحدة (وبتتحدّث لو بقالها أكتر
     من دقيقة)، والفلترة بتحصل على الجهاز بعد نص ثانية من آخر حرف.
   - الملف ده بيتحمّل في /admin/ بس.
   ========================================================================== */
(function () {
  "use strict";

  var SB_URL = "https://xwkyiuuxccdrnipveoto.supabase.co";
  var SB_KEY = "sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR";
  var DEBOUNCE_MS = 450;
  var FRESH_MS = 60 * 1000;
  var LIMIT = 200;

  var AR_D = ["الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت"];
  var AR_M = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"];

  /* ------------------------------------------------------------ تطبيع عربي */
  function norm(s) {
    return String(s == null ? "" : s)
      .replace(/[\u064B-\u0652\u0670\u0640\u06D6-\u06ED]/g, "") // تشكيل وتطويل
      .replace(/[\u0623\u0625\u0622\u0671\u0672\u0673]/g, "\u0627") // أ إ آ ٱ ← ا
      .replace(/[\u0649\u064A\u0626]/g, "\u064A") // ى ئ ← ي
      .replace(/[\u0624]/g, "\u0648") // ؤ ← و
      .replace(/[\u0629]/g, "\u0647") // ة ← ه
      .replace(/[\u0660-\u0669]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0x0660); })
      .replace(/[\u06F0-\u06F9]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0x06F0); })
      .toLowerCase()
      .replace(/[^\p{L}\p{N}]+/gu, " ")
      .trim();
  }
  function digits(s) { return String(s == null ? "" : s).replace(/\D/g, ""); }

  function arDate(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ""));
    if (!m) return "";
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], 12));
    return AR_D[d.getUTCDay()] + " " + d.getUTCDate() + " " + AR_M[d.getUTCMonth()] + " " + m[1];
  }
  function timeLabel(t) {
    var h = parseInt(String(t || ""), 10);
    if (!isFinite(h)) return String(t || "");
    return (h % 12 === 0 ? 12 : h % 12) + ":00 " + (h >= 12 ? "م" : "ص");
  }
  function dateShort(iso) {
    var d = new Date(String(iso || ""));
    if (isNaN(d)) return "";
    return d.toLocaleDateString("ar-EG", { timeZone: "Africa/Cairo", day: "numeric", month: "short" });
  }

  /* ------------------------------------------------------------- Supabase */
  function loggedIn() {
    try { return !!JSON.parse(localStorage.getItem("medad-sb-auth") || "null"); } catch (e) { return false; }
  }
  async function token() {
    if (typeof window.sbToken === "function") { try { return await window.sbToken(); } catch (e) {} }
    try { return (JSON.parse(localStorage.getItem("medad-sb-auth") || "null") || {}).access || null; } catch (e) { return null; }
  }
  async function sb(path) {
    var t = await token();
    if (!t) throw new Error("no session");
    // مهلة قصيرة: البحث ما يعلّقش لو النت بطيء أو الداتابيز مش رادة
    var ctl = new AbortController();
    var to = setTimeout(function () { ctl.abort(); }, 7000);
    try {
      var r = await fetch(SB_URL + path, {
        headers: { apikey: SB_KEY, Authorization: "Bearer " + t },
        signal: ctl.signal
      });
      if (!r.ok) throw new Error(String(r.status));
      var j = await r.json();
      return Array.isArray(j) ? j : [];
    } finally {
      clearTimeout(to);
    }
  }

  async function sbPost(path, body) {
    var t = await token();
    if (!t) throw new Error("no session");
    var ctl = new AbortController();
    var to = setTimeout(function () { ctl.abort(); }, 7000);
    try {
      var r = await fetch(SB_URL + path, {
        method: "POST",
        headers: { apikey: SB_KEY, Authorization: "Bearer " + t, "Content-Type": "application/json" },
        body: JSON.stringify(body || {}),
        signal: ctl.signal
      });
      if (!r.ok) throw new Error(String(r.status));
      var j = await r.json();
      return Array.isArray(j) ? j : [];
    } finally {
      clearTimeout(to);
    }
  }

  /* ---------------------------------------------------------------- الفهرس */
  var index = { items: null, at: 0, loading: null, full: false };

  function bookingItem(b) {
    var date = arDate(b.day);
    return {
      type: "booking",
      id: b.id,
      title: b.name || "(بدون اسم)",
      sub: [b.service, date, timeLabel(b.slot)].filter(Boolean).join(" · "),
      meta: b.phone || "",
      phone: b.phone || "",
      when: b.created_at,
      hay: [b.name, b.phone, b.service, b.day, date, b.slot, b.notes, b.status, dateShort(b.created_at)]
        .map(norm).join(" ")
    };
  }
  function articleItem(a) {
    return {
      type: "article",
      id: a.id,
      title: a.title_ar || a.title_en || a.slug || "(بدون عنوان)",
      sub: [a.category, a.published ? "منشور" : "مسودة", dateShort(a.created_at)].filter(Boolean).join(" · "),
      when: a.created_at,
      hay: [a.title_ar, a.title_en, a.slug, a.excerpt_ar, a.excerpt_en, a.category, a.status].map(norm).join(" ")
    };
  }
  function messageItem(m, kind) {
    return {
      type: "message",
      id: m.id,
      title: m.name || "(بدون اسم)",
      sub: [kind, m.subject, dateShort(m.created_at)].filter(Boolean).join(" · "),
      meta: m.phone || m.email || "",
      body: m.message || "",
      when: m.created_at,
      hay: [m.name, m.phone, m.email, m.subject, m.message, kind].map(norm).join(" ")
    };
  }
  function fileItem(f) {
    return {
      type: "file",
      id: f.id,
      title: f.title_ar || f.title_en || "(بدون عنوان)",
      sub: [f.category, f.published ? "منشور" : "مسودة", dateShort(f.created_at)].filter(Boolean).join(" · "),
      when: f.created_at,
      hay: [f.title_ar, f.title_en, f.description_ar, f.category].map(norm).join(" ")
    };
  }

  function fromState(key) {
    try {
      var s = (typeof ADM_STATE !== "undefined") ? ADM_STATE : null;
      return s && Array.isArray(s[key]) ? s[key] : null;
    } catch (e) { return null; }
  }

  /* اللي اللوحة محمّلاها أصلًا: يبقى البحث شغال من غير أي طلب شبكة */
  function stateItems() {
    var items = [];
    (fromState("bookings") || []).forEach(function (b) { items.push(bookingItem(b)); });
    (fromState("articles") || []).forEach(function (a) { items.push(articleItem(a)); });
    (fromState("files") || []).forEach(function (f) { items.push(fileItem(f)); });
    return items;
  }

  /* الباقي (رسائل وطلبات + أي جدول مش محمّل) بيتجاب مرة واحدة، بالتوازي، بمهلة قصيرة */
  async function extraItems() {
    var jobs = [
      // رسائل وطلبات التواصل: دالة للأدمن بس (الجدولين مالهمش صلاحية قراءة للأدمن)
      sbPost("/rest/v1/rpc/admin_search_messages", { p_limit: LIMIT }),
      fromState("bookings") ? Promise.resolve(null) : sb("/rest/v1/bookings?order=created_at.desc&limit=" + LIMIT + "&select=*"),
      fromState("articles") ? Promise.resolve(null) : sb("/rest/v1/articles?order=created_at.desc&limit=" + LIMIT + "&select=*"),
      fromState("files") ? Promise.resolve(null) : sb("/rest/v1/library_files?order=created_at.desc&limit=" + LIMIT + "&select=*")
    ];
    var res = await Promise.all(jobs.map(function (p) {
      return Promise.resolve(p).catch(function () { return null; });
    }));
    var items = [];
    (res[0] || []).forEach(function (m) { items.push(messageItem(m, m.kind || "رسالة")); });
    (res[1] || []).forEach(function (b) { items.push(bookingItem(b)); });
    (res[2] || []).forEach(function (a) { items.push(articleItem(a)); });
    (res[3] || []).forEach(function (f) { items.push(fileItem(f)); });
    return items;
  }

  function merge(base, extra) {
    var seen = {};
    var out = [];
    (base || []).concat(extra || []).forEach(function (it) {
      var k = it.type + ":" + it.id;
      if (seen[k]) return;
      seen[k] = 1;
      out.push(it);
    });
    return out;
  }

  function ensureIndex() {
    if (index.items && Date.now() - index.at < FRESH_MS) return Promise.resolve(index.items);
    if (index.loading) return Promise.resolve(index.items || []);
    // ١) فهرس فوري من اللي اللوحة محمّلاه
    index.items = stateItems();
    index.at = Date.now();
    index.full = false;
    // ٢) الباقي في الخلفية، وبعدها بيتحدّث العرض لوحده
    index.loading = extraItems().then(function (extra) {
      index.items = merge(index.items, extra);
      index.at = Date.now();
      index.full = true;
      index.loading = null;
      if (input && input.value.trim() && panel && !panel.hidden) run();
      return index.items;
    }, function () {
      index.loading = null;
      index.full = true;
      return index.items;
    });
    return Promise.resolve(index.items);
  }

  /* ---------------------------------------------------------------- البحث */
  var GROUPS = [
    { type: "booking", label: "حجوزات" },
    { type: "article", label: "مقالات" },
    { type: "message", label: "رسائل وطلبات" },
    { type: "file", label: "ملفات" }
  ];
  var PER_GROUP = 6;

  function search(q) {
    var nq = norm(q);
    var dq = digits(q);
    if (!nq && dq.length < 2) return [];
    var out = [];
    (index.items || []).forEach(function (it) {
      var hit = nq ? it.hay.indexOf(nq) !== -1 : false;
      if (!hit && dq.length >= 3 && it.phone && digits(it.phone).indexOf(dq) !== -1) hit = true;
      if (!hit && dq.length >= 4 && digits(it.when).indexOf(dq) !== -1) hit = false;
      if (hit) out.push(it);
    });
    return out;
  }

  /* ------------------------------------------------------------------- UI */
  var wrap = null, input = null, panel = null, timer = null, seq = 0;

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function style() {
    if (document.getElementById("admSearchCss")) return;
    var st = document.createElement("style");
    st.id = "admSearchCss";
    st.textContent =
      ".adm-srch{position:sticky;z-index:55;background:var(--adm-burgundy,#321923);padding:8px 12px 10px;border-bottom:1px solid rgba(177,138,85,.28)}" +
      ".adm-srch .box{display:flex;align-items:center;gap:8px;background:rgba(251,246,236,.10);border:1px solid rgba(177,138,85,.5);border-radius:12px;padding:0 12px;min-height:46px}" +
      ".adm-srch input{flex:1;min-width:0;background:transparent;border:0;color:#FBF6EC;font:inherit;font-size:.95rem;padding:11px 0;outline:none}" +
      ".adm-srch input::placeholder{color:rgba(251,246,236,.6)}" +
      ".adm-srch input::-webkit-search-cancel-button,.adm-srch input::-webkit-search-decoration{-webkit-appearance:none;appearance:none;display:none}" +
      ".adm-srch input::-ms-clear{display:none}" +
      ".adm-srch .clr{background:transparent;border:0;color:#B18A55;font:inherit;font-size:1.2rem;line-height:1;padding:6px;cursor:pointer;display:none}" +
      ".adm-srch.has .clr{display:block}" +
      ".adm-srch .panel{background:#FBF6EC;color:#241018;border-radius:12px;margin-top:8px;max-height:min(60vh,420px);overflow:auto;box-shadow:0 12px 30px rgba(0,0,0,.35)}" +
      ".adm-srch .panel[hidden]{display:none}" +
      ".adm-srch .grp{font-size:.72rem;letter-spacing:.06em;color:#8A6A3F;padding:10px 12px 4px;font-weight:700}" +
      ".adm-srch .row{display:block;width:100%;text-align:right;background:transparent;border:0;border-top:1px solid rgba(36,16,24,.08);padding:10px 12px;font:inherit;cursor:pointer;color:#241018}" +
      ".adm-srch .row:active{background:rgba(177,138,85,.16)}" +
      ".adm-srch .row b{display:block;font-size:.95rem;font-weight:700}" +
      ".adm-srch .row small{display:block;font-size:.78rem;color:#6B5648;margin-top:2px}" +
      ".adm-srch .row .ph{direction:ltr;unicode-bidi:plaintext;display:inline-block;color:#8A6A3F;font-size:.78rem;margin-top:2px}" +
      ".adm-srch .body{display:none;font-size:.82rem;line-height:1.6;color:#3A2A2E;margin-top:6px;white-space:pre-wrap}" +
      ".adm-srch .row.open .body{display:block}" +
      ".adm-srch .empty,.adm-srch .hint{padding:12px;font-size:.85rem;color:#6B5648}" +
      "body.adm-app .adm-srch{margin-bottom:8px}";
    document.head.appendChild(st);
  }

  function mount() {
    if (wrap && document.body.contains(wrap)) return true;
    var appbar = document.querySelector(".adm-appbar");
    if (!appbar) return false;
    style();
    wrap = document.createElement("div");
    wrap.className = "adm-srch";
    wrap.innerHTML =
      '<div class="box">' +
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#B18A55" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-3.5-3.5"></path></svg>' +
        '<input id="admSearchInput" type="search" inputmode="search" autocomplete="off" ' +
          'placeholder="ابحث: اسم، موبايل، تاريخ، عنوان مقال…" aria-label="بحث في لوحة التحكم">' +
        '<button class="clr" type="button" aria-label="مسح البحث">×</button>' +
      '</div>' +
      '<div class="panel" id="admSearchPanel" hidden></div>';
    var push = document.getElementById("admPushBar");
    if (push && push.parentNode) push.parentNode.insertBefore(wrap, push);
    else appbar.parentNode.insertBefore(wrap, appbar.nextSibling);

    input = wrap.querySelector("#admSearchInput");
    panel = wrap.querySelector("#admSearchPanel");
    var clr = wrap.querySelector(".clr");

    input.addEventListener("input", function () {
      wrap.classList.toggle("has", !!input.value);
      clearTimeout(timer);
      timer = setTimeout(run, DEBOUNCE_MS);
    });
    input.addEventListener("focus", function () { ensureIndex(); if (input.value.trim()) run(); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { input.value = ""; wrap.classList.remove("has"); hide(); input.blur(); }
      if (e.key === "Enter") { clearTimeout(timer); run(); }
    });
    clr.addEventListener("click", function () { input.value = ""; wrap.classList.remove("has"); hide(); input.focus(); });
    document.addEventListener("click", function (e) {
      if (wrap && !wrap.contains(e.target)) hide();
    });
    return true;
  }

  function hide() { if (panel) { panel.hidden = true; panel.innerHTML = ""; } }

  async function run() {
    var q = input.value.trim();
    if (!q) return hide();
    var my = ++seq;
    var fresh = panel.hidden || !panel.innerHTML;
    panel.hidden = false;
    if (fresh) panel.innerHTML = '<div class="hint">بيدوّر…</div>';
    await ensureIndex();
    if (my !== seq) return;
    var hits = search(q);
    render(hits, q);
  }

  function render(hits, q) {
    if (!hits.length) {
      var msg = (index.items && index.items.length)
        ? 'مفيش نتايج لـ«' + esc(q) + '».'
        : 'مفيش بيانات متاحة دلوقتي (النت أو الداتابيز مش رادة). جرّب تاني بعد لحظة.';
      panel.innerHTML = '<div class="empty">' + msg + '</div>';
      panel.hidden = false;
      return;
    }
    var html = "";
    var total = 0;
    GROUPS.forEach(function (g) {
      var rows = hits.filter(function (h) { return h.type === g.type; });
      if (!rows.length) return;
      total += rows.length;
      html += '<div class="grp">' + g.label + " (" + rows.length + ")</div>";
      rows.slice(0, PER_GROUP).forEach(function (r) {
        html += '<button type="button" class="row" data-type="' + r.type + '" data-id="' + esc(r.id) + '">' +
          "<b>" + esc(r.title) + "</b>" +
          (r.sub ? "<small>" + esc(r.sub) + "</small>" : "") +
          (r.meta ? '<small class="ph">' + esc(r.meta) + "</small>" : "") +
          (r.body ? '<div class="body">' + esc(r.body) + "</div>" : "") +
          "</button>";
      });
      if (rows.length > PER_GROUP) {
        html += '<div class="hint">و' + (rows.length - PER_GROUP) + " نتيجة كمان — ضيّق البحث شوية.</div>";
      }
    });
    panel.innerHTML = html;
    panel.hidden = false;

    panel.querySelectorAll(".row").forEach(function (el) {
      el.addEventListener("click", function () { open(el); });
    });
    if (total === 0) panel.innerHTML = '<div class="empty">مفيش نتايج.</div>';
  }

  function open(el) {
    var type = el.getAttribute("data-type");
    var id = el.getAttribute("data-id");
    if (type === "message") { el.classList.toggle("open"); return; }
    if (type === "article") {
      hide();
      if (typeof window.admEdit === "function") {
        try { window.admEdit(id); } catch (e) {}
        window.scrollTo({ top: 0, behavior: "smooth" });
      }
      return;
    }
    if (type === "booking") {
      hide();
      if (typeof window.admSetTab === "function") {
        try { window.admSetTab("bookings"); } catch (e) {}
        window.scrollTo({ top: 0, behavior: "smooth" });
      }
      return;
    }
    hide();
  }

  /* الشريط بيتبني بعد ما اللوحة ترسم؛ وبيختفي لو مسجّلش دخول */
  var tries = 0;
  var timer2 = setInterval(function () {
    tries++;
    if (!loggedIn()) { if (wrap) wrap.style.display = "none"; if (tries > 80) clearInterval(timer2); return; }
    if (mount()) {
      wrap.style.display = "block";
      var bar = document.querySelector(".adm-appbar");
      if (bar) wrap.style.top = Math.round(bar.getBoundingClientRect().height) + "px";
      if (tries > 2) clearInterval(timer2);
    } else if (tries > 80) clearInterval(timer2);
  }, 400);

  document.addEventListener("click", function () {
    setTimeout(function () {
      if (!wrap) return;
      wrap.style.display = loggedIn() ? "block" : "none";
    }, 500);
  });
})();
