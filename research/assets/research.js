/* مركز مِداد للبحث القانوني — محرك البحث والفلاتر.
   البحث المحلي بيدوّر في فهرس مبني من ملفات المشروع نفسها (research/index.json) من غير طلبات لمواقع خارجية.
   البحث على الويب اختياري، وطلبه ما بيبدأش إلا لما المستخدم يضغط زر «ابحث في المواقع». */
(function () {
  "use strict";

  var TRUST = { official: "رسمي", academic: "أكاديمي", professional: "مهني", unofficial: "غير رسمي", commercial: "تجاري" };
  var TYPE = {
    legislation: "تشريع", gazette: "جريدة رسمية", judiciary: "قضاء", ministry: "جهة حكومية",
    professional: "نقابة/مهني", academic: "أكاديمي", database: "قاعدة بيانات",
    international: "دولي", research: "بحث"
  };
  var COUNTRY = {
    EG: "مصر", SA: "السعودية", AE: "الإمارات", KW: "الكويت", QA: "قطر", BH: "البحرين",
    OM: "عمان", JO: "الأردن", IQ: "العراق", MA: "المغرب", TN: "تونس", DZ: "الجزائر",
    LB: "لبنان", INT: "دولي"
  };
  // أسماء الحالات دي لازم تطابق scripts/check-sources.py حرف بحرف
  var STATUS = {
    ok: { label: "متاح", cls: "ok" },
    blocked: { label: "يحجب الوصول الآلي", cls: "warn" },
    ratelimit: { label: "حدّد الطلبات (429)", cls: "warn" },
    notfound: { label: "الصفحة غير موجودة", cls: "bad" },
    server_error: { label: "خطأ من الخادم", cls: "bad" },
    tls: { label: "فشل شهادة TLS", cls: "bad" },
    timeout: { label: "ما ردّش في المهلة", cls: "warn" },
    network: { label: "تعذر الاتصال", cls: "bad" },
    unchecked: { label: "غير متحقق", cls: "" }
  };
  function statusMap() {
    var m = {};
    Object.keys(STATUS).forEach(function (k) { m[k] = STATUS[k].label; });
    return m;
  }
  var SPEC = {
    general: "عام", civil: "مدني", procedure: "مرافعات", evidence: "إثبات", criminal: "جنائي",
    criminal_procedure: "إجراءات جنائية", commercial: "تجاري", companies: "شركات", investment: "استثمار",
    admin: "إداري", admin_judiciary: "قضاء إداري", labour: "عمل", social_insurance: "تأمينات",
    family: "أحوال شخصية", rent: "إيجارات", realestate: "عقاري", notary: "شهر عقاري", tax: "ضرائب",
    banking: "مصرفي", ip: "ملكية فكرية", arbitration: "تحكيم", pil: "دولي خاص", public_intl: "دولي عام",
    consumer: "حماية مستهلك", data: "حماية بيانات", cyber: "جرائم إلكترونية", competition: "منافسة",
    insurance: "تأمين", environment: "بيئة", maritime: "بحري ونقل", enforcement: "تنفيذ", constitutional: "دستوري"
  };

  function norm(s) {
    if (!s) return "";
    return String(s).toLowerCase()
      .replace(/[\u064B-\u0652\u0670\u0640]/g, "")
      .replace(/[\u0623\u0625\u0622]/g, "\u0627")
      .replace(/\u0649/g, "\u064A")
      .replace(/\u0629/g, "\u0647")
      .replace(/[\u0660-\u0669]/g, function (d) { return String(d.charCodeAt(0) - 0x0660); })
      .replace(/[\u06F0-\u06F9]/g, function (d) { return String(d.charCodeAt(0) - 0x06F0); })
      .replace(/[\u200E\u200F\u061C]/g, "");
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c];
    });
  }
  function hl(text, terms) {
    var out = esc(text);
    terms.forEach(function (t) {
      if (t.length < 2) return;
      var re = new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi");
      out = out.replace(re, "<mark>$1</mark>");
    });
    return out;
  }
  function snippet(body, terms) {
    if (!body) return "";
    var n = norm(body), pos = -1;
    for (var i = 0; i < terms.length; i++) {
      var p = n.indexOf(terms[i]);
      if (p >= 0 && (pos < 0 || p < pos)) pos = p;
    }
    if (pos < 0) return body.slice(0, 190);
    var start = Math.max(0, pos - 70);
    return (start > 0 ? "…" : "") + body.slice(start, start + 220) + (body.length > start + 220 ? "…" : "");
  }
  function parseQuery(q, mode) {
    var terms = [], exclude = [], phrase = null;
    var m = q.match(/"([^"]+)"/);
    if (m) { phrase = norm(m[1]).trim(); q = q.replace(m[0], " "); }
    q.split(/\s+/).forEach(function (w) {
      if (!w) return;
      if (w[0] === "-" && w.length > 1) exclude.push(norm(w.slice(1)));
      else terms.push(norm(w));
    });
    if (mode === "phrase" && !phrase && terms.length) { phrase = terms.join(" "); terms = []; }
    return { terms: terms, exclude: exclude, phrase: phrase, all: mode !== "any" };
  }
  function scoreDoc(d, q) {
    var t = norm(d.title), s = norm(d.sub || ""), b = norm(d.body || ""), total = 0, hits = 0;
    for (var i = 0; i < q.exclude.length; i++) {
      if (t.indexOf(q.exclude[i]) >= 0 || b.indexOf(q.exclude[i]) >= 0) return -1;
    }
    if (q.phrase) {
      if (t.indexOf(q.phrase) >= 0) total += 20;
      if (s.indexOf(q.phrase) >= 0) total += 8;
      if (b.indexOf(q.phrase) >= 0) total += 6;
      if (!total) return -1;
      hits++;
    }
    for (var j = 0; j < q.terms.length; j++) {
      var w = q.terms[j], got = 0;
      if (t.indexOf(w) >= 0) got += 12;
      if (s.indexOf(w) >= 0) got += 5;
      var c = b.split(w).length - 1;
      if (c) got += Math.min(c, 6);
      if (!got) { if (q.all) return -1; else continue; }
      hits++; total += got;
    }
    if (!q.terms.length && !q.phrase) return 0;
    if (hits === 0) return -1;   // «أي كلمة» برضه محتاج كلمة واحدة على الأقل
    return total + hits * 2;
  }

  var state = { docs: [], query: "", mode: "all", sort: "relevance", filters: {} };
  var webState = { activeQuery: "", resultsQuery: "", results: [], sourcesOk: 0, sourcesTotal: 0, noValidResults: false, loading: false, error: false, controller: null, seq: 0 };
  var WEB_SEARCH_URL = "https://medad-search-api.elatsh.workers.dev/search?q=";

  function statusChip(chk) {
    var st = (chk && chk.status) || "unchecked";
    var meta = STATUS[st] || STATUS.unchecked;
    var when = chk && chk.at ? " · فُحص " + chk.at.slice(0, 10) : "";
    return '<span class="rs-chip ' + meta.cls + '">' + meta.label + when + "</span>";
  }
  function sourceItem(d, terms) {
    var c = d.check || {};
    var url = d.url || "";
    var manual = d.search_mode === "manual" || c.status === "blocked" || c.status === "timeout" || c.status === "unreachable";
    var chips = [
      '<span class="rs-chip trust">' + (TRUST[d.trust] || "غير محدد") + "</span>",
      '<span class="rs-chip">' + (TYPE[d.type] || d.type || "") + "</span>",
      '<span class="rs-chip">' + (COUNTRY[d.country] || d.country || "") + "</span>",
      '<span class="rs-chip">' + (d.cost === "paid" ? "مدفوع" : d.cost === "mixed" ? "مجاني/مدفوع" : "مجاني") + "</span>",
      statusChip(c)
    ];
    var link = url
      ? '<a class="rs-btn rs-btn-ghost" style="padding:6px 12px;font-size:.78rem;display:inline-block;margin-top:9px" href="' + esc(url) + '" target="_blank" rel="noopener">' + (manual ? "افتح المصدر وابحث يدويًا" : "افتح المصدر") + "</a>"
      : '<span class="rs-chip bad">مفيش رابط مؤكد</span>';
    return '<div class="rs-item"><h3>' + (url ? '<a href="' + esc(url) + '" target="_blank" rel="noopener">' + hl(d.title, terms) + "</a>" : hl(d.title, terms)) + "</h3>" +
      '<p class="sub">' + hl(d.sub || "", terms) + "</p>" +
      (d.body ? '<p class="snip">' + hl(snippet(d.body, terms), terms) + "</p>" : "") +
      '<div class="rs-chips">' + chips.join("") +
      (d.specs_ar || []).filter(function (x) { return x !== "عام"; }).slice(0, 3).map(function (x) { return '<span class="rs-chip">' + esc(x) + "</span>"; }).join("") +
      "</div>" + link + "</div>";
  }
  function articleItem(d, terms) {
    return '<div class="rs-item"><h3><a href="' + esc(d.url) + '">' + hl(d.title, terms) + "</a></h3>" +
      '<p class="sub">' + hl(d.sub || "", terms) + "</p>" +
      '<p class="snip">' + hl(snippet(d.body, terms), terms) + "</p>" +
      '<div class="rs-chips"><span class="rs-chip trust">نص تشريعي</span><span class="rs-chip">' + esc(d.law || "") + '</span><span class="rs-chip ok">من مكتبة القوانين</span></div></div>';
  }

  function searchPanel(q) {
    var term = (q || "").trim();
    if (!term) return "";
    var list = state.docs.filter(function (d) { return d.kind === "source" && d.search && d.search.url; });
    if (!list.length) return "";
    var enc = encodeURIComponent(term);
    var items = list.map(function (d) {
      var st = d.search.status === "ok" ? "" : (d.search.status === "blocked" ? " · بيمنع الفحص الآلي" : " · ما ردّش وقت الفحص");
      return '<a class="rs-go" href="' + esc(d.search.url.replace("{q}", enc)) + '" target="_blank" rel="noopener">' + esc(d.title) + '<span>' + st + "</span></a>";
    }).join("");
    return '<div class="rs-panel"><h3>ابحث عن «' + esc(term) + '» جوه المصادر دي</h3>' +
      '<p class="rs-note">دول ' + list.length + ' مصدر عندهم صفحة بحث بنفع نمرّرلها الكلمة. الضغط بيفتح صفحة النتايج على الموقع نفسه — النتايج بتظهر عندهم، مش هنا. والمواقع اللي بتمنع الفحص الآلي بتفتح عادي في المتصفح.</p>' +
      '<div class="rs-gos">' + items + "</div></div>";
  }

  function cleanPlainText(value) {
    var text = String(value == null ? "" : value).replace(/<[^>]*>/g, " ");
    var decoder = document.createElement("textarea");
    decoder.innerHTML = text;
    return decoder.value.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
  }

  function safeWebUrl(value) {
    var raw = String(value == null ? "" : value).trim();
    if (!raw) return "";
    try {
      var url = new URL(raw, location.href);
      return url.protocol === "https:" || url.protocol === "http:" ? url.href : "";
    } catch (_) { return ""; }
  }

  function normalizeWebResults(results) {
    return results.map(function (item) {
      item = item || {};
      return {
        title: cleanPlainText(item.title),
        source: cleanPlainText(item.source),
        snippet: cleanPlainText(item.snippet),
        url: safeWebUrl(item.url)
      };
    }).filter(function (item) { return item.title && item.source && item.url; });
  }

  function webCoverageNote() {
    return '<p class="rs-note rs-web-coverage">دي نتايج جزئية من خدمات الويب المتصلة، مش من كل مصادر القاعدة. المصادر اللي ردت: ' +
      esc(webState.sourcesOk) + ' من ' + esc(webState.sourcesTotal) + '. كل مقتطف خارجي ومن المصدر المعروض.</p>';
  }

  function renderWebSearch() {
    var box = document.getElementById("rsWebResults");
    var details = document.getElementById("rsWebDisclosure");
    var summary = document.getElementById("rsWebSummary");
    var button = document.getElementById("rsWebSearchButton");
    if (!box || !details) return;
    var q = String(state.query || "").trim();
    var active = q && webState.activeQuery === q;
    if (button) {
      button.disabled = !q || webState.loading;
      button.textContent = webState.loading ? "جارٍ البحث في المواقع…" : "ابحث في المواقع";
    }
    if (!active || (!webState.loading && !webState.error && webState.resultsQuery !== q)) {
      details.hidden = true;
      details.open = false;
      box.innerHTML = "";
      return;
    }
    details.hidden = false;
    var html = "";
    if (webState.loading) {
      html = '<div class="rs-empty">جارٍ البحث في المواقع. نتايج البحث المحلي فوق هتفضل ظاهرة.</div>';
      if (summary) summary.textContent = "نتايج الويب: جارٍ البحث";
    } else if (webState.error) {
      html = '<div class="rs-empty">نتايج الويب مش متاحة دلوقتي. <button type="button" class="rs-btn rs-btn-ghost" id="rsWebRetry">إعادة المحاولة</button></div>' + searchPanel(q);
      if (summary) summary.textContent = "نتايج الويب: الخدمة مش متاحة";
    } else if (webState.noValidResults) {
      html = webCoverageNote() + '<div class="rs-empty">مفيش نتايج صالحة للعرض.</div>';
      if (summary) summary.textContent = "نتايج الويب: مفيش نتايج صالحة للعرض";
    } else if (!webState.results.length) {
      html = webCoverageNote() + '<div class="rs-empty">مفيش نتايج ويب للكلمة دي.</div>';
      if (summary) summary.textContent = "نتايج الويب: مفيش نتايج";
    } else {
      html = webCoverageNote() + '<div class="rs-web-list">' + webState.results.map(function (item) {
        return '<article class="rs-item rs-web-item"><h3><a href="' + esc(item.url) + '" target="_blank" rel="noopener noreferrer">' + esc(item.title) + "</a></h3>" +
          '<div class="rs-chips"><span class="rs-chip">نتيجة من مصدر خارجي</span></div>' +
          '<p class="sub">المصدر: ' + esc(item.source) + "</p>" +
          (item.snippet ? '<p class="snip"><span class="rs-external-label">مقتطف خارجي:</span> ' + esc(item.snippet) + "</p>" : "") + "</article>";
      }).join("") + "</div>";
      if (summary) summary.textContent = "نتايج الويب: " + webState.results.length + " نتيجة خارجية";
    }
    box.innerHTML = html;
    var retry = document.getElementById("rsWebRetry");
    if (retry) retry.addEventListener("click", function () { requestWebSearch(q); });
  }

  function syncWebSearch() {
    var q = String(state.query || "").trim();
    var panel = document.getElementById("rsWebPanel");
    if (panel) panel.hidden = !q;
    if (webState.activeQuery && webState.activeQuery !== q) {
      webState.seq++;
      if (webState.controller) webState.controller.abort();
      webState.controller = null;
      webState.activeQuery = "";
      webState.resultsQuery = "";
      webState.results = [];
      webState.sourcesOk = 0;
      webState.sourcesTotal = 0;
      webState.noValidResults = false;
      webState.loading = false;
      webState.error = false;
    }
    renderWebSearch();
  }

  function requestWebSearch(query) {
    var q = String(query || "").trim();
    if (!q) return;
    webState.seq++;
    var requestId = webState.seq;
    if (webState.controller) webState.controller.abort();
    var controller = window.AbortController ? new AbortController() : null;
    webState.controller = controller;
    webState.activeQuery = q;
    webState.resultsQuery = "";
    webState.results = [];
    webState.sourcesOk = 0;
    webState.sourcesTotal = 0;
    webState.noValidResults = false;
    webState.loading = true;
    webState.error = false;
    var details = document.getElementById("rsWebDisclosure");
    if (details) { details.hidden = false; details.open = true; }
    renderWebSearch();
    var options = { headers: { Accept: "application/json" }, mode: "cors" };
    if (controller) options.signal = controller.signal;
    var timeout = setTimeout(function () {
      if (requestId !== webState.seq) return;
      if (controller) controller.abort();
      if (webState.controller === controller) webState.controller = null;
      webState.seq++;
      webState.loading = false;
      webState.error = true;
      webState.results = [];
      renderWebSearch();
    }, 15000);
    fetch(WEB_SEARCH_URL + encodeURIComponent(q), options).then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    }).then(function (data) {
      if (requestId !== webState.seq || q !== String(state.query || "").trim()) return;
      if (!data || !Array.isArray(data.results) || !Number.isFinite(data.sources_ok) || !Number.isFinite(data.sources_total)) throw new Error("Invalid response");
      var results = normalizeWebResults(data.results);
      webState.results = results;
      webState.resultsQuery = q;
      webState.sourcesOk = data.sources_ok;
      webState.sourcesTotal = data.sources_total;
      webState.noValidResults = data.results.length > 0 && !results.length;
      webState.loading = false;
      webState.error = data.sources_total > 0 && data.sources_ok === 0;
      renderWebSearch();
    }).catch(function () {
      if (requestId !== webState.seq || q !== String(state.query || "").trim()) return;
      webState.results = [];
      webState.loading = false;
      webState.noValidResults = false;
      webState.error = true;
      renderWebSearch();
    }).finally(function () { clearTimeout(timeout); });
  }

  function render() {
    syncWebSearch();
    var q = parseQuery(state.query, state.mode);
    var out = [], terms = q.terms.concat(q.phrase ? [q.phrase] : []);
    state.docs.forEach(function (d) {
      if (state.filters.kind && state.filters.kind !== "all" && d.kind !== state.filters.kind) return;
      if (state.filters.type && state.filters.type !== "all" && d.type !== state.filters.type) return;
      if (state.filters.country && state.filters.country !== "all" && d.country !== state.filters.country) return;
      if (state.filters.spec && state.filters.spec !== "all" && (d.specs || []).indexOf(state.filters.spec) < 0) return;
      if (state.filters.trust && state.filters.trust !== "all" && d.trust !== state.filters.trust) return;
      if (state.filters.status && state.filters.status !== "all" && ((d.check || {}).status || "unchecked") !== state.filters.status) return;
      var sc = state.query.trim() ? scoreDoc(d, q) : 1;
      if (sc < 0) return;
      out.push({ d: d, sc: sc });
    });
    if (state.sort === "recent") {
      out.sort(function (a, b) { return String((b.d.check || {}).at || "").localeCompare(String((a.d.check || {}).at || "")); });
    } else if (state.sort === "title") {
      out.sort(function (a, b) { return String(a.d.title).localeCompare(String(b.d.title), "ar"); });
    } else {
      out.sort(function (a, b) { return b.sc - a.sc; });
    }
    var box = document.getElementById("rsResults");
    if (!box) return;
    var count = document.getElementById("rsCount");
    if (count) count.textContent = out.length + " نتيجة";
    if (!out.length) {
      box.innerHTML = '<div class="rs-empty">مفيش نتائج مطابقة في الفهرس المحلي.<br>' +
        "البحث هنا بيدوّر في قاعدة المصادر ونصوص المواد القانونية بس. لو بتدوّر على موضوع في مقالات الموقع، استخدم " +
        '<a href="/search/">بحث الموقع</a>.</div>';
      return;
    }
    box.innerHTML = out.slice(0, 60).map(function (r) {
      return r.d.kind === "article" ? articleItem(r.d, terms) : sourceItem(r.d, terms);
    }).join("");
  }

  function fillSelect(el, map, first) {
    if (!el) return;
    var html = '<option value="all">' + first + "</option>";
    Object.keys(map).forEach(function (k) { html += '<option value="' + k + '">' + map[k] + "</option>"; });
    el.innerHTML = html;
  }

  function initSearch() {
    var form = document.getElementById("rsForm");
    var input = document.getElementById("rsQuery");
    if (!form || !input) return;
    ["kind", "type", "country", "spec", "trust", "status"].forEach(function (k) {
      var el = document.getElementById("rsF" + k);
      if (el) el.addEventListener("change", function () { state.filters[k] = el.value; render(); });
    });
    var sortEl = document.getElementById("rsSort");
    if (sortEl) sortEl.addEventListener("change", function () { state.sort = sortEl.value; render(); });
    document.querySelectorAll(".rs-mode").forEach(function (b) {
      b.addEventListener("click", function () {
        document.querySelectorAll(".rs-mode").forEach(function (x) { x.setAttribute("aria-pressed", "false"); });
        b.setAttribute("aria-pressed", "true");
        state.mode = b.dataset.mode; render();
      });
    });
    var webButton = document.getElementById("rsWebSearchButton");
    if (webButton) webButton.addEventListener("click", function () { state.query = input.value; render(); requestWebSearch(state.query); });
    form.addEventListener("submit", function (e) { e.preventDefault(); state.query = input.value; render(); });
    input.addEventListener("input", function () { state.query = input.value; render(); });
    var u = new URLSearchParams(location.search).get("q");
    if (u) { input.value = u; state.query = u; }
    render();
  }

  function initBrowse() {
    var box = document.getElementById("rsBrowse");
    if (!box) return;
    var filters = {};
    ["country", "type", "spec", "trust", "status"].forEach(function (k) {
      var el = document.getElementById("rsB" + k);
      if (el) el.addEventListener("change", function () { filters[k] = el.value; draw(); });
    });
    function draw() {
      var rows = state.docs.filter(function (d) {
        if (d.kind !== "source") return false;
        if (filters.country && filters.country !== "all" && d.country !== filters.country) return false;
        if (filters.type && filters.type !== "all" && d.type !== filters.type) return false;
        if (filters.spec && filters.spec !== "all" && (d.specs || []).indexOf(filters.spec) < 0) return false;
        if (filters.trust && filters.trust !== "all" && d.trust !== filters.trust) return false;
        if (filters.status && filters.status !== "all" && ((d.check || {}).status || "unchecked") !== filters.status) return false;
        return true;
      });
      var c = document.getElementById("rsBCount");
      if (c) c.textContent = rows.length + " مصدر";
      box.innerHTML = rows.map(function (d) {
        var chk = d.check || {};
        var st = STATUS[chk.status || "unchecked"] || STATUS.unchecked;
        return "<tr><td><a href=\"" + esc(d.url) + '" target="_blank" rel="noopener">' + esc(d.title) + "</a></td>" +
          "<td>" + (COUNTRY[d.country] || d.country) + "</td><td>" + (TYPE[d.type] || d.type) + "</td>" +
          "<td>" + (TRUST[d.trust] || "") + "</td><td>" + (d.cost === "paid" ? "مدفوع" : d.cost === "mixed" ? "مجاني/مدفوع" : "مجاني") + "</td>" +
          "<td><span class=\"rs-chip " + st.cls + "\">" + st.label + "</span></td>" +
          "<td style=\"white-space:nowrap\">" + (chk.at ? chk.at.slice(0, 10) : "—") + "</td></tr>";
      }).join("");
    }
    draw();
  }

  function initReview() {
    var box = document.getElementById("rsReview");
    if (!box) return;
    retryFn = initReview;
    showLoading(true); showError(false);
    fetch("/research/sources.json", { cache: "no-store" }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (doc) {
      showLoading(false);
      var pending = (doc.sources || []).filter(function (s) { return s.review === "pending"; });
      var c = document.getElementById("rsReviewCount");
      if (c) c.textContent = pending.length + " مصدر";
      if (!pending.length) {
        box.innerHTML = '<div class="rs-empty">مفيش مصادر بانتظار المراجعة دلوقتي.</div>';
        return;
      }
      box.innerHTML = pending.map(function (s) {
        return '<div class="rs-item" data-id="' + esc(s.id) + '"><h3>' + esc(s.name) + "</h3>" +
          '<p class="sub">' + esc(s.url || "") + " · " + (COUNTRY[s.country] || s.country) + " · " + (TYPE[s.type] || s.type) + "</p>" +
          (s.notes ? '<p class="snip">' + esc(s.notes) + "</p>" : "") +
          '<div class="rs-chips">' + statusChip(s.check) + '</div>' +
          '<div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">' +
          '<button class="rs-btn" style="padding:7px 14px;font-size:.8rem" data-act="approve" data-id="' + esc(s.id) + '">اعتمد</button>' +
          '<button class="rs-btn rs-btn-ghost" style="padding:7px 14px;font-size:.8rem" data-act="reject" data-id="' + esc(s.id) + '">ارفض</button>' +
          "</div></div>";
      }).join("");
      var out = document.getElementById("rsPatch");
      var decisions = {};
      box.addEventListener("click", function (e) {
        var b = e.target.closest("button[data-act]");
        if (!b) return;
        decisions[b.dataset.id] = b.dataset.act;
        var card = b.closest(".rs-item");
        card.style.opacity = ".55";
        card.querySelectorAll("button").forEach(function (x) { x.disabled = true; });
        if (out) {
          out.value = JSON.stringify({ decided_at: new Date().toISOString().slice(0, 10), decisions: decisions }, null, 1);
        }
      });
    }).catch(function (err) {
      showLoading(false); showError(true);
      box.innerHTML = "";
      if (window.console && console.warn) console.warn("review list failed:", err && err.message);
    });
  }

  function showLoading(on) {
    var el = document.getElementById("rsLoading");
    if (el) el.hidden = !on;
  }
  function showError(on) {
    var el = document.getElementById("rsError");
    if (el) el.hidden = !on;
  }

  var retryFn = null;

  function boot() {
    var mode = document.body.dataset.rs;
    if (!mode) return;
    retryFn = boot;
    var retry = document.getElementById("rsRetry");
    if (retry && !retry.dataset.bound) {
      retry.dataset.bound = "1";
      retry.addEventListener("click", function () { if (retryFn) retryFn(); });
    }
    showLoading(true); showError(false);
    fetch("/research/index.json", { cache: "no-store" }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (data) {
      if (!data || !data.docs || !data.docs.length) throw new Error("فهرس فاضي");
      showLoading(false); showError(false);
      state.docs = data.docs || [];
      if (mode === "search") { fillSelect(document.getElementById("rsFcountry"), COUNTRY, "كل الدول"); fillSelect(document.getElementById("rsFtype"), TYPE, "كل الأنواع"); fillSelect(document.getElementById("rsFspec"), SPEC, "كل التخصصات"); fillSelect(document.getElementById("rsFtrust"), TRUST, "كل درجات الموثوقية"); fillSelect(document.getElementById("rsFstatus"), statusMap(), "كل الحالات"); initSearch(); }
      if (mode === "browse") { fillSelect(document.getElementById("rsBcountry"), COUNTRY, "كل الدول"); fillSelect(document.getElementById("rsBtype"), TYPE, "كل الأنواع"); fillSelect(document.getElementById("rsBspec"), SPEC, "كل التخصصات"); fillSelect(document.getElementById("rsBtrust"), TRUST, "كل درجات الموثوقية"); fillSelect(document.getElementById("rsBstatus"), statusMap(), "كل الحالات"); initBrowse(); }
      if (mode === "review") initReview();
    }).catch(function (err) {
      showLoading(false); showError(true);
      var box = document.getElementById("rsResults");
      if (box) box.innerHTML = "";
      var tbl = document.getElementById("rsBrowse");
      if (tbl) tbl.innerHTML = "";
      var rev = document.getElementById("rsReview");
      if (rev) rev.innerHTML = "";
      if (window.console && console.warn) console.warn("research index failed:", err && err.message);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
