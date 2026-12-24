/* ==========================================================================
   مِداد — لوحة التحكم: طبقة الموبايل (تُحمّل مع نسخة /admin/ فقط)
   بتضيف: محرر مقالات مخصص للموبايل، حفظ تلقائي، معاينة داخل التطبيق،
   رفع صورة من الكاميرا/الجاليري، وشريط حفظ ثابت أسفل الشاشة.
   الملف ده مش بيتحمّل في أي صفحة عامة على الموقع.
   ========================================================================== */
(function () {
  "use strict";

  var doc = document;
  doc.body.classList.add("adm-app");

  /* ---------------------------------------------------------------- أدوات */
  function q(sel, root) { return (root || doc).querySelector(sel); }
  function qa(sel, root) { return Array.prototype.slice.call((root || doc).querySelectorAll(sel)); }
  function esc2(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function txt(s) { return String(s == null ? "" : s); }

  /* ------------------------------------------------------- شريط التطبيق */
  function buildAppbar() {
    if (q(".adm-appbar")) return;
    var bar = doc.createElement("div");
    bar.className = "adm-appbar";
    bar.innerHTML =
      '<span class="adm-mark">م</span>' +
      '<span class="adm-title"><b>مِداد — لوحة التحكم</b><small>MEDAD ADMIN</small></span>' +
      '<button type="button" class="adm-gold" id="admInstallBtn" style="display:none">تثبيت</button>' +
      '<button type="button" onclick="adminLogout()">خروج</button>';
    doc.body.insertBefore(bar, doc.body.firstChild);

    var off = doc.createElement("div");
    off.className = "adm-offline";
    off.textContent = "مفيش اتصال بالإنترنت. التعديلات بتتحفظ على الجهاز وهتترفع لما النت يرجع.";
    bar.parentNode.insertBefore(off, bar.nextSibling);

    function netState() { doc.body.classList.toggle("adm-is-offline", navigator.onLine === false); }
    window.addEventListener("online", netState);
    window.addEventListener("offline", netState);
    netState();
  }

  /* ----------------------------------------------- تثبيت التطبيق (PWA) */
  var deferredPrompt = null;
  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    deferredPrompt = e;
    var b = doc.getElementById("admInstallBtn");
    if (b) b.style.display = "";
    var box = doc.getElementById("admInstallBox");
    if (box) box.classList.add("show");
  });
  window.addEventListener("appinstalled", function () {
    deferredPrompt = null;
    var b = doc.getElementById("admInstallBtn");
    if (b) b.style.display = "none";
    var box = doc.getElementById("admInstallBox");
    if (box) box.classList.remove("show");
  });
  function doInstall() {
    if (!deferredPrompt) {
      alert("التثبيت مش متاح دلوقتي من المتصفح ده.\n\nمن كروم: اضغط قائمة المتصفح (⋮) ثم «إضافة إلى الشاشة الرئيسية».");
      return;
    }
    deferredPrompt.prompt();
    deferredPrompt.userChoice.then(function () { deferredPrompt = null; });
  }
  window.admInstall = doInstall;

  /* ------------------------------------------------ توست أسفل الشاشة */
  var toastEl = null;
  function toast(html, sticky) {
    if (!toastEl) {
      toastEl = doc.createElement("div");
      toastEl.className = "adm-toast";
      doc.body.appendChild(toastEl);
    }
    toastEl.innerHTML = html;
    requestAnimationFrame(function () { toastEl.classList.add("show"); });
    clearTimeout(toastEl._t);
    if (!sticky) toastEl._t = setTimeout(function () { toastEl.classList.remove("show"); }, 6000);
    return toastEl;
  }
  function hideToast() { if (toastEl) toastEl.classList.remove("show"); }
  window.admToast = toast;

  /* ------------------------------------- تشغيل النشر فورًا (Worker خارجي) */
  // المفتاح مش هنا: الـWorker بيتحقق من جلسة الأدمن بتاعة Supabase نفسها.
  // لو الـWorker وقع، مفيش مشكلة: الجدولة العادية بتولّد الصفحة بعد شوية.
  var PUBLISH_WORKER = "https://medad-publish.elatsh.workers.dev/";
  function triggerPublish() {
    try {
      var a = sbAuth();
      if (!a || !a.access) return;
      var ctrl = new AbortController();
      var t = setTimeout(function () { ctrl.abort(); }, 6000);
      fetch(PUBLISH_WORKER, {
        method: "POST",
        headers: { Authorization: "Bearer " + a.access },
        signal: ctrl.signal,
      })
        .then(function (r) { clearTimeout(t); return r.json().catch(function () { return {}; }); })
        .then(function (d) { if (d && d.ok) console.log("publish trigger ok", d.commit || "throttled"); })
        .catch(function () { /* الجدولة العادية هتغطي */ });
    } catch (e) { /* ignore */ }
  }
  window.admTriggerPublish = triggerPublish;

  /* --------------------------------------- متابعة ظهور المقال على الموقع */
  var pollTimers = {};
  function watchLive(slug, title) {
    var url = "https://medadlegal.github.io/articles/" + slug + "/";
    if (pollTimers[slug]) return;
    var started = Date.now();
    function attempt() {
      fetch(url, { cache: "no-store", mode: "cors" })
        .then(function (r) {
          if (r.ok) {
            clearInterval(pollTimers[slug]);
            delete pollTimers[slug];
            toast("<b>ظهر على الموقع.</b> المقال بقى متاح للزوار.", true);
            var t = toastEl;
            var a = doc.createElement("a");
            a.href = url; a.target = "_blank"; a.rel = "noopener"; a.textContent = "افتح المقال";
            t.appendChild(a);
            var b = doc.createElement("button");
            b.type = "button"; b.textContent = "تم"; b.onclick = hideToast;
            t.appendChild(b);
            return;
          }
          if (Date.now() - started > 20 * 60 * 1000) {
            clearInterval(pollTimers[slug]);
            delete pollTimers[slug];
            toast("المقال لسه مش ظاهر على الموقع بعد ٢٠ دقيقة. جرّب تحديث الصفحة، ولو فضل ناقص ابعت للمساعد.", true);
          }
        })
        .catch(function () { /* اتصال مؤقت — نكمل المحاولة */ });
    }
    attempt();
    pollTimers[slug] = setInterval(attempt, 15000);
  }

  /* ----------------------------------------------------- نقل عربي → لاتيني */
  var MAP = {
    "ا": "a", "أ": "a", "إ": "e", "آ": "a", "ٱ": "a", "ء": "a", "ئ": "e", "ؤ": "o",
    "ب": "b", "ت": "t", "ث": "th", "ج": "g", "ح": "h", "خ": "kh", "د": "d", "ذ": "z",
    "ر": "r", "ز": "z", "س": "s", "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z",
    "ع": "a", "غ": "gh", "ف": "f", "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "و": "w", "ى": "a", "ي": "y", "ة": "a", "ﻻ": "la"
  };
  function slugify(s) {
    s = txt(s).replace(/[\u064B-\u0652\u0670\u0640]/g, "");
    var out = "";
    for (var i = 0; i < s.length; i++) {
      var ch = s[i];
      if (MAP[ch]) out += MAP[ch];
      else if (/[A-Za-z0-9]/.test(ch)) out += ch.toLowerCase();
      else if (/\s|[-_/،,.:؛;()]/.test(ch)) out += "-";
    }
    return out.replace(/-+/g, "-").replace(/^-|-$/g, "").slice(0, 70);
  }
  window.admSlugSuggest = function () {
    var f = q("#admRoot form");
    if (!f) return;
    var title = f.title_ar.value || f.title_en.value || "";
    var s = slugify(title);
    if (!s) { alert("اكتب عنوان الأول وأنا أقترح الرابط."); return; }
    f.slug.value = s;
    f.slug.dispatchEvent(new Event("input", { bubbles: true }));
  };

  /* ------------------------------------------------------- الحفظ التلقائي */
  function draftKey(id) { return "medad-adm-draft:" + (id || "new"); }
  function collect(f) {
    var o = {};
    qa("input,textarea,select", f).forEach(function (el) {
      if (!el.name) return;
      o[el.name] = el.type === "checkbox" ? el.checked : el.value;
    });
    return o;
  }
  function restoreDraft(f, d) {
    Object.keys(d).forEach(function (k) {
      var el = f.elements[k];
      if (!el) return;
      if (el.type === "checkbox") el.checked = !!d[k];
      else el.value = d[k];
    });
    var path = f.elements.image_path ? f.elements.image_path.value : "";
    updateImgPreview(path);
    f.dispatchEvent(new Event("input", { bubbles: true }));
  }
  function wireAutosave(f, id) {
    var note = q("#admDraftNote");
    var timer = null;
    f.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        try {
          var payload = collect(f);
          payload.__ts = Date.now();
          localStorage.setItem(draftKey(id), JSON.stringify(payload));
          if (note) note.textContent = "حفظ تلقائي " + new Date().toLocaleTimeString("ar-EG", { hour: "2-digit", minute: "2-digit" });
        } catch (e) { /* التخزين مقفول — نتجاهل */ }
      }, 700);
    });
    // استرجاع مسودة أحدث من آخر حفظ على السيرفر
    var raw = null;
    try { raw = localStorage.getItem(draftKey(id)); } catch (e) {}
    if (raw) {
      var d = null;
      try { d = JSON.parse(raw); } catch (e) {}
      var serverTs = 0;
      try {
        var a = (ADM_STATE.articles || []).filter(function (x) { return x.id === id; })[0];
        if (a && a.updated_at) serverTs = Date.parse(a.updated_at) || 0;
      } catch (e) {}
      if (d && d.__ts && d.__ts > serverTs + 5000) {
        var bar = doc.createElement("div");
        bar.className = "adm-install show";
        bar.innerHTML = '<span style="flex:1">فيه تعديلات محفوظة على الجهاز من ' +
          esc2(new Date(d.__ts).toLocaleString("ar-EG")) + " مش مرفوعة.</span>" +
          '<button type="button" id="admRestoreDraft">استرجاع</button>' +
          '<button type="button" id="admDropDraft" style="background:transparent;color:inherit;border:1px solid currentColor">تجاهل</button>';
        f.insertBefore(bar, f.firstChild);
        q("#admRestoreDraft", bar).onclick = function () { restoreDraft(f, d); bar.remove(); };
        q("#admDropDraft", bar).onclick = function () {
          try { localStorage.removeItem(draftKey(id)); } catch (e) {}
          bar.remove();
        };
      }
    }
  }

  /* ------------------------------------------------------- معاينة الصورة */
  function updateImgPreview(path) {
    var img = q("#admImgThumb"), meta = q("#admImgMeta");
    path = txt(path).trim();
    if (img) {
      if (path) {
        img.src = /^https?:/.test(path) ? path : "https://medadlegal.github.io/" + path.replace(/^\/+/, "");
        img.style.display = "";
      } else {
        img.removeAttribute("src");
        img.style.display = "none";
      }
    }
    if (meta) meta.textContent = path || "مفيش صورة مختارة";
  }
  window.admPickImage = function () {
    var inp = q("#admImgInput");
    if (inp) inp.click();
  };
  function wireImage(f, id) {
    var inp = q("#admImgInput");
    var sel = q("#admImgSelect");
    if (sel) {
      sel.addEventListener("change", function () {
        if (!sel.value) return;
        f.image_path.value = sel.value;
        updateImgPreview(sel.value);
        f.image_path.dispatchEvent(new Event("input", { bubbles: true }));
      });
    }
    if (f.image_path) {
      f.image_path.addEventListener("input", function () { updateImgPreview(f.image_path.value); });
    }
    if (!inp) return;
    inp.addEventListener("change", function () {
      var file = inp.files && inp.files[0];
      if (!file) return;
      if (!/^image\//.test(file.type)) { alert("الملف مش صورة."); return; }
      if (file.size > 8 * 1024 * 1024) { alert("الصورة أكبر من ٨ ميجا. صغّرها وجرب تاني."); return; }
      var ext = (file.name.split(".").pop() || "jpg").toLowerCase().replace(/[^a-z0-9]/g, "");
      var base = (f.slug && f.slug.value ? f.slug.value : "article").replace(/[^a-z0-9-]/gi, "") || "article";
      var path = "articles/" + base + "-" + Date.now() + "." + ext;
      toast("جارٍ رفع الصورة…", true);
      sbToken().then(function (t) {
        if (!t) throw new Error("انتهت الجلسة. سجّل الدخول تاني.");
        return fetch(SB.url + "/storage/v1/object/media/" + path, {
          method: "POST",
          headers: {
            apikey: SB.key,
            Authorization: "Bearer " + t,
            "Content-Type": file.type,
            "x-upsert": "false"
          },
          body: file
        });
      }).then(function (r) {
        if (!r.ok) return r.text().then(function (t) { throw new Error(t.slice(0, 160)); });
        var url = SB.url + "/storage/v1/object/public/media/" + path;
        f.image_path.value = url;
        updateImgPreview(url);
        f.image_path.dispatchEvent(new Event("input", { bubbles: true }));
        toast("اترفعت الصورة. اضغط «حفظ» عشان تثبت على المقال.", false);
      }).catch(function (e) {
        toast("فشل رفع الصورة: " + esc2(e.message || e), false);
      });
    });
  }

  /* --------------------------------------------------------- أدوات النص */
  function wrapSelection(ta, before, after, placeholder) {
    var s = ta.selectionStart, e = ta.selectionEnd;
    var val = ta.value;
    var sel = val.slice(s, e) || placeholder || "";
    var out = before + sel + after;
    ta.value = val.slice(0, s) + out + val.slice(e);
    var caret = s + before.length + sel.length;
    ta.focus();
    ta.setSelectionRange(caret, caret);
    ta.dispatchEvent(new Event("input", { bubbles: true }));
  }
  window.admFmt = function (kind) {
    var f = q("#admRoot form");
    if (!f) return;
    var ta = f.body_ar;
    if (!ta) return;
    if (kind === "p") wrapSelection(ta, "<p>", "</p>", "اكتب الفقرة هنا");
    else if (kind === "h2") wrapSelection(ta, "<h2>", "</h2>", "عنوان رئيسي");
    else if (kind === "h3") wrapSelection(ta, "<h3>", "</h3>", "عنوان فرعي");
    else if (kind === "strong") wrapSelection(ta, "<strong>", "</strong>", "نص مهم");
    else if (kind === "quote") wrapSelection(ta, '<blockquote><p>', "</p></blockquote>", "نص المادة أو الاقتباس");
    else if (kind === "ul") wrapSelection(ta, '<ul class="bullets"><li>', "</li></ul>", "نقطة");
    else if (kind === "ol") wrapSelection(ta, "<ol><li>", "</li></ol>", "خطوة");
    else if (kind === "hr") wrapSelection(ta, "\n<hr>\n", "", "");
    else if (kind === "a") {
      var url = prompt("رابط الويب (مثال: https://medadlegal.github.io/book/)");
      if (!url) return;
      wrapSelection(ta, '<a href="' + url + '">', "</a>", "نص الرابط");
    }
  };

  /* --------------------------------------------------------- المعاينة */
  window.cmsPreview = function () {
    var f = q("#admRoot form");
    if (!f) { alert("افتح مقالًا أولًا"); return; }
    var title = txt(f.title_ar && f.title_ar.value).trim() || "معاينة";
    var body = txt(f.body_ar && f.body_ar.value);
    var img = txt(f.image_path && f.image_path.value).trim();
    var src = img ? (/^https?:/.test(img) ? img : "https://medadlegal.github.io/" + img.replace(/^\/+/, "")) : "";
    var box = doc.createElement("div");
    box.className = "adm-preview";
    box.innerHTML =
      '<div class="adm-preview-bar"><b>معاينة — لسه مش منشورة</b>' +
      '<button type="button" id="admPrevClose">رجوع للمحرر</button></div>' +
      "<article>" +
      (src ? '<img class="adm-preview-img" src="' + esc2(src) + '" alt="">' : "") +
      "<h1>" + esc2(title) + "</h1>" + body + "</article>";
    doc.body.appendChild(box);
    doc.body.style.overflow = "hidden";
    q("#admPrevClose", box).onclick = function () {
      box.remove();
      doc.body.style.overflow = "";
    };
  };

  /* ------------------------------------------------------- محرر الموبايل */
  function field(label, inner, hint) {
    return '<div class="adm-field"><span>' + label + "</span>" + inner +
      (hint ? '<div class="adm-hint">' + hint + "</div>" : "") + "</div>";
  }

  window.admEditorHTML = function (a) {
    a = a || {};
    var isNew = !a.id;
    var v = function (k) { return esc2(txt(a[k])); };
    var json = function (k) {
      try { return esc2(typeof a[k] === "string" ? a[k] : JSON.stringify(a[k] || "")); }
      catch (e) { return ""; }
    };
    var cats = Object.keys(CATS).map(function (k) {
      return '<option value="' + k + '"' + (a.category === k ? " selected" : "") + ">" + esc2(CATS[k].ar) + "</option>";
    }).join("");
    var imgOpts = [];
    (ADM_STATE.articles || []).forEach(function (x) {
      if (x.image_path && imgOpts.indexOf(x.image_path) < 0) imgOpts.push(x.image_path);
    });
    var imgSelect = '<select id="admImgSelect"><option value="">— اختر صورة موجودة في الموقع —</option>' +
      imgOpts.map(function (p) {
        return '<option value="' + esc2(p) + '"' + (p === a.image_path ? " selected" : "") + ">" + esc2(p) + "</option>";
      }).join("") + "</select>";

    var body =
      '<div class="adm-editor">' +
      field("العنوان",
        '<textarea name="title_ar" rows="2" placeholder="عنوان المقال" required>' + v("title_ar") + "</textarea>") +
      field("الرابط (slug)",
        '<input name="slug" dir="ltr" inputmode="latin" pattern="[a-z0-9-]+" placeholder="why-medad" value="' + v("slug") + '"' +
        (isNew ? "" : " readonly") + ">" +
        (isNew ? '<button type="button" class="btn btn-ghost" onclick="admSlugSuggest()">اقترح من العنوان</button>' : ""),
        isNew ? "حروف إنجليزي صغيرة وأرقام وشرطات. ده الجزء اللي هيبان في لينك المقال." : "الرابط مش بيتغير بعد النشر عشان اللينكات القديمة متكسرش.") +
      field("المقتطف",
        '<textarea name="excerpt_ar" rows="3" placeholder="سطرين يظهرون في كروت المقالات وفي نتائج جوجل">' + v("excerpt_ar") + "</textarea>") +
      field("نص المقال",
        '<div class="adm-toolbar">' +
        '<button type="button" onclick="admFmt(\'p\')">فقرة</button>' +
        '<button type="button" onclick="admFmt(\'h2\')">عنوان</button>' +
        '<button type="button" onclick="admFmt(\'h3\')">عنوان فرعي</button>' +
        '<button type="button" onclick="admFmt(\'strong\')"><b>عريض</b></button>' +
        '<button type="button" onclick="admFmt(\'ul\')">نقاط</button>' +
        '<button type="button" onclick="admFmt(\'ol\')">ترقيم</button>' +
        '<button type="button" onclick="admFmt(\'quote\')">اقتباس</button>' +
        '<button type="button" onclick="admFmt(\'a\')">رابط</button>' +
        '<button type="button" onclick="admFmt(\'hr\')">فاصل</button>' +
        '<button type="button" onclick="cmsPreview()">معاينة</button>' +
        "</div>" +
        '<div class="adm-body-wrap"><textarea name="body_ar" rows="14" placeholder="اكتب المقال هنا. تقدر تستخدم الأزرار فوق.">' + v("body_ar") + "</textarea></div>",
        "HTML بسيط مسموح: &lt;p&gt; &lt;h2&gt; &lt;strong&gt; &lt;blockquote&gt; &lt;ul&gt;") +
      field("الصورة الرئيسية",
        '<div class="adm-img-preview">' +
        '<img id="admImgThumb" alt="" onerror="this.style.display=\'none\'"' + (a.image_path ? "" : ' style="display:none"') + ">" +
        '<div class="adm-img-meta" id="admImgMeta">' + esc2(txt(a.image_path) || "مفيش صورة مختارة") + "</div>" +
        '<button type="button" class="btn btn-ghost" onclick="admPickImage()">رفع صورة</button>' +
        "</div>" +
        '<input type="file" id="admImgInput" accept="image/*" style="display:none">' +
        '<input name="image_path" dir="ltr" placeholder="https://… أو assets/articles/…" value="' + v("image_path") + '">' +
        imgSelect) +
      '<div class="adm-row two">' +
      field("القسم", '<select name="category">' + cats + "</select>") +
      field("دقائق القراءة", '<input name="mins" type="number" min="1" inputmode="numeric" value="' + (a.mins || 5) + '">') +
      "</div>" +
      '<div class="adm-publish-toggle">' +
      '<input type="checkbox" name="published" id="admPublished"' + (a.published ? " checked" : "") + ">" +
      '<label class="adm-pt-text" for="admPublished"><b>منشور على الموقع</b>' +
      "<small>لو مقفول، المقال يتحفظ كمسودة ومش هيظهر للزوار.</small></label>" +
      "</div>" +
      '<details class="adm-advanced"><summary style="cursor:pointer;font-size:.88rem;padding:8px 0">بيانات متقدمة (إنجليزي، SEO، أسئلة، مصادر)</summary>' +
      '<div style="display:grid;gap:12px;margin-top:8px">' +
      field("العنوان بالإنجليزية", '<input name="title_en" dir="ltr" value="' + v("title_en") + '">') +
      field("المقتطف بالإنجليزية", '<textarea name="excerpt_en" dir="ltr" rows="2">' + v("excerpt_en") + "</textarea>") +
      field("النص بالإنجليزية", '<textarea name="body_en" dir="ltr" rows="6">' + v("body_en") + "</textarea>") +
      field("عنوان SEO", '<input name="seo_title_ar" value="' + v("seo_title_ar") + '">') +
      field("وصف SEO", '<textarea name="seo_desc_ar" rows="2">' + v("seo_desc_ar") + "</textarea>") +
      field("عنوان المشاركة", '<input name="share_title_ar" value="' + v("share_title_ar") + '">') +
      field("العنوان الصغير (kicker)", '<input name="kicker_ar" value="' + v("kicker_ar") + '">') +
      field("دقائق القراءة (نص)", '<input name="read_minutes_ar" value="' + v("read_minutes_ar") + '">') +
      field("معرّف فيديو يوتيوب", '<input name="video_id" dir="ltr" value="' + v("video_id") + '">') +
      field("الفهرس (JSON)", '<textarea name="toc_ar" dir="ltr" rows="2" placeholder=\'["عنوان"]\'>' + json("toc_ar") + "</textarea>") +
      field("الأسئلة الشائعة (JSON)", '<textarea name="faq_ar" dir="ltr" rows="3" placeholder=\'[{"q":"","a":""}]\'>' + json("faq_ar") + "</textarea>") +
      field("المصادر (JSON)", '<textarea name="sources_ar" dir="ltr" rows="3">' + json("sources_ar") + "</textarea>") +
      field("مقالات ذات صلة (JSON)", '<textarea name="related" dir="ltr" rows="2">' + json("related") + "</textarea>") +
      "</div></details>" +
      '<div class="adm-draft-note" id="admDraftNote"></div>' +
      '<button type="submit" hidden>حفظ</button>' +
      (a.id ? '<div id="admVersions"></div>' : "") +
      "</div>" +
      '<div class="adm-savebar">' +
      '<button type="button" class="adm-close" onclick="admCancel()" aria-label="رجوع">✕</button>' +
      '<button type="submit" class="adm-save">حفظ</button>' +
      '<button type="button" class="adm-save-pub" id="admSavePublish">حفظ ونشر</button>' +
      "</div>";

    var head =
      '<div class="section-head"><div><span class="eyebrow">MEDAD ADMIN</span>' +
      "<h2>" + (isNew ? "مقال جديد" : "تعديل مقال") + "</h2></div>" +
      '<button class="btn btn-ghost" onclick="admCancel()">رجوع</button></div>';

    var html = head + '<form class="card" onsubmit="admSave(event,\'' + (a.id || "") + '\')">' + body + "</form>";

    setTimeout(function () {
      var f = q("#admRoot form");
      if (!f) return;
      updateImgPreview(txt(a.image_path));
      wireImage(f, a.id);
      wireAutosave(f, a.id);
      var pubBtn = q("#admSavePublish");
      if (pubBtn) {
        pubBtn.addEventListener("click", function () {
          if (f.published) f.published.checked = true;
          if (f.requestSubmit) f.requestSubmit();
          else f.querySelector('button[type=submit]').click();
        });
      }
      if (a.id && typeof cmsVersionsHTML === "function") {
        var box = q("#admVersions");
        if (box) box.innerHTML = cmsVersionsHTML(a.id);
      }
    }, 0);

    return html;
  };

  /* ----------------------------------------- بعد الحفظ: توست ومتابعة النشر */
  var _admSave = window.admSave;
  window.admSave = function (ev, id) {
    var f = ev.target;
    var wasPublished = f.published ? f.published.checked : false;
    var slug = f.slug ? txt(f.slug.value).trim() : "";
    var title = f.title_ar ? txt(f.title_ar.value).trim() : "";
    var p = _admSave.call(this, ev, id);
    if (!p || !p.then) return p;
    return p.then(function () {
      // نجاح = المحرر اتقفل (admSave بيعمل ADM_STATE.edit=null)
      if (ADM_STATE.edit === null || ADM_STATE.edit === undefined) {
        try { localStorage.removeItem(draftKey(id)); } catch (e) {}
        if (wasPublished && slug) {
          toast("<b>اتحفظ ونُشر.</b> " + (id
            ? "التعديل بيظهر على الموقع خلال دقيقة إلى دقيقتين."
            : "صفحة المقال بتظهر على الموقع خلال دقيقة إلى دقيقتين."), true);
          var a = doc.createElement("a");
          a.href = "https://medadlegal.github.io/articles/" + slug + "/";
          a.target = "_blank"; a.rel = "noopener"; a.textContent = "افتح الصفحة";
          toastEl.appendChild(a);
          var b = doc.createElement("button");
          b.type = "button"; b.textContent = "تم"; b.onclick = hideToast;
          toastEl.appendChild(b);
          triggerPublish();                  // ask the Worker to build the page now
          if (!id) watchLive(slug, title);   // a new page: follow it until it is live
        } else {
          toast("<b>اتحفظ.</b> المقال محفوظ كمسودة.", false);
        }
      }
    });
  };

  /* ------------------------------------ زر التثبيت داخل اللوحة + التهيئة */
  var _paintAdmin = window.paintAdmin;
  window.paintAdmin = function () {
    _paintAdmin.apply(this, arguments);
    var root = doc.getElementById("admRoot");
    if (!root) return;
    document.title = "مِداد — لوحة التحكم";
    if (!doc.getElementById("admInstallBox")) {
      var box = doc.createElement("div");
      box.className = "adm-install" + (deferredPrompt ? " show" : "");
      box.id = "admInstallBox";
      box.innerHTML = "<span style=\"flex:1\">ثبّت لوحة التحكم على شاشة الموبايل وتفتح على طول من غير ما تكتب اللينك.</span>" +
        '<button type="button" onclick="admInstall()">تثبيت</button>';
      root.insertBefore(box, root.firstChild);
    }
  };

  buildAppbar();
  window.addEventListener("hashchange", function () { if (q(".adm-appbar")) q(".adm-appbar").style.display = ""; });
})();
