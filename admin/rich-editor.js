/* ==========================================================================
   مِداد — محرر المقالات: نسخة مصغّرة من الورد
   - ورقة A4 بحدود وهوامش، والكتابة WYSIWYG (اللي بتشوفه هو اللي بيتنشر)
   - شريط تنسيق: نوع الخط وحجمه ولونه وتظليله، عريض/مائل/تحته خط/مشطوب،
     عناوين بمستويات، قوايم مرقّمة ونقط، محاذاة واتجاه، مسافة أسطر، جداول،
     إدراج صور وروابط، بحث واستبدال، تراجع وإعادة، مسح التنسيق
   - تصدير Word (.docx) و PDF من نفس المحرر
   - النص بيتحفظ في نفس العمود القديم (body_ar) كـHTML نظيف بوسوم الموقع،
     فالمقال المنشور زي ما هو. الملف بيتحمّل في /admin/ و app.html بس.
   ========================================================================== */
(function () {
  "use strict";
  if (window.__medadRichEditor) return;
  window.__medadRichEditor = true;

  var PH = "اكتب المقال هنا…";
  var ALLOWED_PASTE = /^(P|H1|H2|H3|H4|H5|H6|STRONG|B|EM|I|U|S|UL|OL|LI|BLOCKQUOTE|BR|A|HR|TABLE|THEAD|TBODY|TR|TD|TH|DIV|SPAN|SMALL|SUB|SUP)$/;

  var FONTS = [["", "الخط الافتراضي"], ["Cairo", "Cairo"], ["IBM Plex Sans Arabic", "IBM Plex"], ["Tahoma", "Tahoma"], ["Arial", "Arial"], ["Times New Roman", "Times New Roman"]];
  var SIZES = [["", "الحجم"], ["14px", "14"], ["16px", "16"], ["18px", "18"], ["20px", "20"], ["24px", "24"], ["28px", "28"], ["32px", "32"]];
  var COLORS = ["#321923", "#B18A55", "#8A6A34", "#221F1C", "#6B6259", "#B3261E", "#1F5C3A", "#1B4F72"];
  var HILITES = ["none", "#FFF2CC", "#F3E7D6", "#E8F1E4", "#FDECEA", "#E3EEF7"];
  var SPACING = [["1", "1.0"], ["1.15", "1.15"], ["1.5", "1.5"], ["1.75", "1.75"], ["2", "2.0"]];

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  /* ------------------------------------------------------------ الأيقونات */
  var ICON = {
    bullets: '<svg viewBox="0 0 20 20"><circle cx="4" cy="5" r="1.4" fill="currentColor" stroke="none"/><circle cx="4" cy="10" r="1.4" fill="currentColor" stroke="none"/><circle cx="4" cy="15" r="1.4" fill="currentColor" stroke="none"/><path d="M8 5h9M8 10h9M8 15h9"/></svg>',
    numbers: '<svg viewBox="0 0 20 20"><path d="M8 5h9M8 10h9M8 15h9"/><text x="1" y="7" font-size="6.4" fill="currentColor" stroke="none">1</text><text x="1" y="12" font-size="6.4" fill="currentColor" stroke="none">2</text><text x="1" y="17" font-size="6.4" fill="currentColor" stroke="none">3</text></svg>',
    right: '<svg viewBox="0 0 20 20"><path d="M3 5h14M7 10h10M3 15h14"/></svg>',
    center: '<svg viewBox="0 0 20 20"><path d="M3 5h14M5 10h10M3 15h14"/></svg>',
    left: '<svg viewBox="0 0 20 20"><path d="M3 5h14M3 10h10M3 15h14"/></svg>',
    justify: '<svg viewBox="0 0 20 20"><path d="M3 5h14M3 10h14M3 15h14"/></svg>',
    link: '<svg viewBox="0 0 20 20"><path d="M8.5 11.5a3 3 0 0 0 4.2 0l2.1-2.1a3 3 0 0 0-4.2-4.2l-1 1"/><path d="M11.5 8.5a3 3 0 0 0-4.2 0l-2.1 2.1a3 3 0 0 0 4.2 4.2l1-1"/></svg>',
    undo: '<svg viewBox="0 0 20 20"><path d="M4 9h7.5a3.5 3.5 0 0 1 0 7H8"/><path d="M7 5.5 3.5 9 7 12.5"/></svg>',
    redo: '<svg viewBox="0 0 20 20"><path d="M16 9H8.5a3.5 3.5 0 0 0 0 7H12"/><path d="M13 5.5 16.5 9 13 12.5"/></svg>',
    table: '<svg viewBox="0 0 20 20"><rect x="2.5" y="4" width="15" height="12" rx="1.5"/><path d="M2.5 8h15M2.5 12h15M7.5 4v12M12.5 4v12"/></svg>',
    image: '<svg viewBox="0 0 20 20"><rect x="2.5" y="4" width="15" height="12" rx="1.5"/><circle cx="7" cy="8" r="1.3"/><path d="m3 14 4-4 3 3 3-3 4 4"/></svg>',
    find: '<svg viewBox="0 0 20 20"><circle cx="8.5" cy="8.5" r="4.5"/><path d="m12 12 4 4"/></svg>',
    more: '<svg viewBox="0 0 20 20"><circle cx="5" cy="10" r="1.4" fill="currentColor" stroke="none"/><circle cx="10" cy="10" r="1.4" fill="currentColor" stroke="none"/><circle cx="15" cy="10" r="1.4" fill="currentColor" stroke="none"/></svg>',
    word: '<svg viewBox="0 0 20 20"><path d="M4 3h8l4 4v10H4z"/><path d="M12 3v4h4"/><path d="m6.5 11 1 4 1.2-3 1.2 3 1-4"/></svg>',
    pdf: '<svg viewBox="0 0 20 20"><path d="M4 3h8l4 4v10H4z"/><path d="M12 3v4h4"/><path d="M6.5 12.5h7"/><path d="M6.5 15h4.5"/></svg>',
    dirR: '<svg viewBox="0 0 20 20"><path d="M3 5h6M3 9h9M3 13h6"/><path d="m13 6 4 4-4 4"/></svg>',
    dirL: '<svg viewBox="0 0 20 20"><path d="M11 5h6M8 9h9M11 13h6"/><path d="m7 6-4 4 4 4"/></svg>',
    clear: '<svg viewBox="0 0 20 20"><path d="M4 15h12"/><path d="m6 4 8 8"/><path d="M14 4 6 12"/></svg>'
  };

  /* ------------------------------------------------------- اختيار النص */
  var saved = null;
  document.addEventListener("selectionchange", function () {
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return;
    var r = sel.getRangeAt(0);
    var n = r.commonAncestorContainer;
    var el = n && n.nodeType === 1 ? n : (n ? n.parentNode : null);
    var surface = el && el.closest ? el.closest(".re-surface") : null;
    if (surface) saved = { s: surface, r: r.cloneRange() };
  });

  function restoreSel(surface) {
    try { surface.focus({ preventScroll: true }); } catch (e) { surface.focus(); }
    if (saved && saved.s === surface) {
      try {
        var sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(saved.r);
      } catch (e) { /* النص اتغير — نكمل من مكان المؤشر */ }
    }
  }

  function exec(surface, name, val, css) {
    restoreSel(surface);
    try { document.execCommand("styleWithCSS", false, !!css); } catch (e) {}
    try { document.execCommand(name, false, val == null ? null : val); } catch (e) {}
    afterEdit(surface);
  }

  function afterEdit(surface) {
    push(surface);
    markEmpty(surface);
    syncStates(surface);
  }

  /* ------------------------------------------------- حفظ في الخانة القديمة */
  function push(surface) {
    var ta = surface.__reTarget;
    if (!ta) return;
    var html = serialize(surface);
    if (ta.value === html) return;
    ta.value = html;
    try { ta.dispatchEvent(new Event("input", { bubbles: true })); } catch (e) {}
  }

  function markEmpty(surface) {
    var hasText = (surface.textContent || "").replace(/[\s\u00a0]+/g, "") !== "";
    var hasBox = !!surface.querySelector("img,table,hr");
    surface.setAttribute("data-re-empty", hasText || hasBox ? "0" : "1");
  }

  /* ------------------------------------------------------ تنظيف عند الحفظ */
  function swapAll(root, from, to) {
    Array.prototype.forEach.call(root.querySelectorAll(from), function (el) {
      if (el.attributes.length) return;
      var n = document.createElement(to);
      n.innerHTML = el.innerHTML;
      el.parentNode.replaceChild(n, el);
    });
  }

  function serialize(surface) {
    var clone = surface.cloneNode(true);
    Array.prototype.forEach.call(clone.querySelectorAll("[contenteditable]"), function (el) {
      el.removeAttribute("contenteditable");
    });
    Array.prototype.forEach.call(clone.querySelectorAll("[data-re-empty]"), function (el) {
      el.removeAttribute("data-re-empty");
    });
    swapAll(clone, "div", "p");
    swapAll(clone, "b", "strong");
    swapAll(clone, "i", "em");
    var html = clone.innerHTML;
    html = html.replace(/<br\s*\/?>/gi, "<br>");
    html = html.replace(/(?:\s*<p>(?:\s|<br>|&nbsp;)*<\/p>)+\s*$/i, "");
    var rest = html.replace(/<p>(?:\s|<br>|&nbsp;)*<\/p>/gi, "").replace(/(\s|<br>|&nbsp;)+/gi, "");
    if (!rest) return "";
    return html.trim();
  }

  /* --------------------------------------------------- حالة أزرار الشريط */
  function syncStates(surface) {
    var bar = surface.__reBar;
    if (!bar) return;
    var simple = { bold: "bold", italic: "italic", underline: "underline", strike: "strikeThrough" };
    Object.keys(simple).forEach(function (k) {
      var b = bar.querySelector('[data-cmd="' + k + '"]');
      if (!b) return;
      var on = false;
      try { on = document.queryCommandState(simple[k]); } catch (e) {}
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    var blocks = { ul: "insertUnorderedList", ol: "insertOrderedList", justifyRight: "justifyRight", justifyCenter: "justifyCenter", justifyLeft: "justifyLeft", justifyFull: "justifyFull" };
    Object.keys(blocks).forEach(function (k) {
      var b = bar.querySelector('[data-cmd="' + k + '"]');
      if (!b) return;
      var on = false;
      try { on = document.queryCommandState(blocks[k]); } catch (e) {}
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    var sel = bar.querySelector(".re-style");
    if (sel) {
      var block = "";
      try { block = String(document.queryCommandValue("formatBlock") || "").toLowerCase().replace(/[<>]/g, ""); } catch (e) {}
      if (block === "div") block = "p";
      if (block === "h1") block = "h2";
      if (block === "h5" || block === "h6") block = "h4";
      if (["p", "h2", "h3", "h4", "blockquote"].indexOf(block) < 0) block = "p";
      if (sel.value !== block) sel.value = block;
    }
  }

  /* --------------------------------------------------------- لصق من الورد */
  function cleanPasted(html) {
    var parsed;
    try { parsed = new DOMParser().parseFromString(html, "text/html"); } catch (e) { return null; }
    if (!parsed || !parsed.body) return null;
    var out = document.createElement("div");
    function walk(src, dst) {
      Array.prototype.forEach.call(src.childNodes, function (n) {
        if (n.nodeType === 3) { dst.appendChild(document.createTextNode(n.nodeValue)); return; }
        if (n.nodeType !== 1) return;
        var tag = n.tagName.toUpperCase();
        if (tag === "SCRIPT" || tag === "STYLE" || tag === "META" || tag === "LINK" || tag === "TITLE") return;
        if (tag === "BR") { dst.appendChild(document.createElement("br")); return; }
        if (tag === "A") {
          var a = document.createElement("a");
          var href = (n.getAttribute("href") || "").trim();
          if (/^(https?:\/\/|mailto:|\/|#)/i.test(href)) a.setAttribute("href", href);
          walk(n, a);
          if (a.textContent.trim() || a.querySelector("br")) dst.appendChild(a);
          return;
        }
        if (!ALLOWED_PASTE.test(tag)) { walk(n, dst); return; }
        var use = tag === "H1" ? "h2" : (/^H[5-6]$/.test(tag) ? "h4" : (/^H[3-4]$/.test(tag) ? "h3" : tag.toLowerCase()));
        if (use === "span" || use === "small" || use === "sub" || use === "sup" || use === "s") { walk(n, dst); return; }
        var el = document.createElement(use);
        walk(n, el);
        if (!el.textContent.trim() && !el.querySelector("br,img")) return;
        dst.appendChild(el);
      });
    }
    walk(parsed.body, out);
    return out.innerHTML;
  }

  /* --------------------------------------------------------- أدوات مساعدة */
  function blocksInSelection(surface) {
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return [];
    var range = sel.getRangeAt(0);
    var all = surface.querySelectorAll("p,h1,h2,h3,h4,h5,h6,li,blockquote,td,th,div");
    var out = [];
    if (!range.collapsed) {
      Array.prototype.forEach.call(all, function (b) {
        try { if (range.intersectsNode(b)) out.push(b); } catch (e) {}
      });
    }
    if (out.length) return out;
    var n = range.startContainer;
    var el = n && n.nodeType === 1 ? n : (n ? n.parentNode : null);
    el = el && el.closest ? el.closest("p,h1,h2,h3,h4,h5,h6,li,blockquote,td,th,div") : null;
    if (el && surface.contains(el)) return [el];
    return [];
  }

  function walkText(root, fn) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(fn);
  }

  function setSize(surface, px) {
    if (!px) return;
    restoreSel(surface);
    try { document.execCommand("styleWithCSS", false, true); } catch (e) {}
    try { document.execCommand("fontSize", false, "7"); } catch (e) {}
    Array.prototype.forEach.call(surface.querySelectorAll('span[style*="xxx-large"], font[size="7"]'), function (el) {
      el.style.fontSize = px;
      if (el.tagName === "FONT") el.removeAttribute("size");
    });
    afterEdit(surface);
  }

  function setSpacing(surface, mult) {
    var blocks = blocksInSelection(surface);
    if (!blocks.length) { alert("حدّد فقرة الأول."); return; }
    blocks.forEach(function (b) { b.style.lineHeight = mult; });
    afterEdit(surface);
  }

  function insertTable(surface, rows, cols) {
    rows = Math.max(1, Math.min(20, rows || 3));
    cols = Math.max(1, Math.min(8, cols || 3));
    var html = '<table style="width:100%;border-collapse:collapse;margin:14px 0"><tbody>';
    for (var r = 0; r < rows; r++) {
      html += "<tr>";
      for (var c = 0; c < cols; c++) {
        var tag = r === 0 ? "th" : "td";
        var st = r === 0
          ? "border:1px solid #D9CDB8;padding:7px 9px;background:#F6EEE0;font-weight:700;text-align:start"
          : "border:1px solid #D9CDB8;padding:7px 9px;text-align:start";
        html += "<" + tag + ' style="' + st + '"><br></' + tag + ">";
      }
      html += "</tr>";
    }
    html += '</tbody></table><p><br></p>';
    exec(surface, "insertHTML", html);
  }

  function insertImage(surface, url) {
    if (!url) return;
    exec(surface, "insertHTML", '<p><img src="' + esc(url) + '" alt="" style="max-width:100%;height:auto;border-radius:8px"></p>');
  }

  function uploadInlineImage(surface, file) {
    if (!file) return;
    if (!/^image\//.test(file.type)) { alert("الملف مش صورة."); return; }
    if (file.size > 8 * 1024 * 1024) { alert("الصورة أكبر من ٨ ميجا. صغّرها وجرب تاني."); return; }
    if (typeof window.sbToken !== "function" || typeof window.SB === "undefined") {
      alert("مش قادر أرفع الصورة دلوقتي. جرّب تحط رابط صورة.");
      return;
    }
    var ext = (file.name.split(".").pop() || "jpg").toLowerCase().replace(/[^a-z0-9]/g, "");
    var path = "articles/inline-" + Date.now() + "." + ext;
    window.sbToken().then(function (t) {
      if (!t) throw new Error("انتهت الجلسة. سجّل الدخول تاني.");
      return fetch(window.SB.url + "/storage/v1/object/media/" + path, {
        method: "POST",
        headers: { apikey: window.SB.key, Authorization: "Bearer " + t, "Content-Type": file.type, "x-upsert": "false" },
        body: file
      });
    }).then(function (r) {
      if (!r.ok) return r.text().then(function (t) { throw new Error(t.slice(0, 160)); });
      insertImage(surface, window.SB.url + "/storage/v1/object/public/media/" + path);
    }).catch(function (e) {
      alert("فشل رفع الصورة: " + (e && e.message || e));
    });
  }

  function countMatches(surface, q) {
    if (!q) return 0;
    var n = 0;
    walkText(surface, function (node) { n += node.nodeValue.split(q).length - 1; });
    return n;
  }

  function replaceAll(surface, q, rep) {
    if (!q) return 0;
    var n = 0;
    walkText(surface, function (node) {
      if (node.nodeValue.indexOf(q) < 0) return;
      n += node.nodeValue.split(q).length - 1;
      node.nodeValue = node.nodeValue.split(q).join(rep);
    });
    afterEdit(surface);
    return n;
  }

  /* ------------------------------------------------------------ التصدير */
  function docTitle(surface) {
    var box = surface && surface.__reTitle;
    return box ? (box.textContent || "").trim() : "";
  }

  function safeName(s) {
    var t = String(s || "").trim().replace(/[\\/:*?"<>|]+/g, "-").replace(/\s+/g, "-");
    return t.slice(0, 60) || "medad-article";
  }

  function download(blob, name) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 2000);
  }

  function exportWord(surface) {
    var html = serialize(surface);
    if (!html) { alert("المقال فاضي — مفيش حاجة تتصدّر."); return; }
    if (!window.MedadDocx || typeof window.MedadDocx.build !== "function") {
      alert("مولّد ملف الوورد لسه بيتحمّل. استنى ثانية وجرّب تاني.");
      return;
    }
    var t = docTitle(surface);
    var body = (t ? "<h1>" + esc(t) + "</h1>" : "") + html;
    window.MedadDocx.build(body, { title: t, author: "مِداد للمحاماة", rtl: true }).then(function (blob) {
      download(blob, safeName(t || "مقال") + ".docx");
    }).catch(function (e) {
      alert("فشل تصدير الوورد: " + (e && e.message || e));
    });
  }

  function exportPdf() {
    try { window.print(); } catch (e) {
      alert("المتصفح مش سامح بالطباعة. جرّب من قائمة المتصفح ← مشاركة ← طباعة.");
    }
  }

  /* ---------------------------------------------------------- بناء المحرر */
  function el(tag, cls, html) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }

  function btn(cmd, label, html, text) {
    var b = el("button", "re-btn" + (text ? " re-btn-txt" : ""), html);
    b.type = "button";
    b.setAttribute("data-cmd", cmd);
    b.setAttribute("aria-label", label);
    b.setAttribute("title", label);
    return b;
  }

  function selEl(cls, label, options) {
    var s = el("select", "re-sel " + cls);
    s.setAttribute("aria-label", label);
    s.innerHTML = options.map(function (o) { return '<option value="' + esc(o[0]) + '">' + esc(o[1]) + "</option>"; }).join("");
    return s;
  }

  function buildBar(surface) {
    var bar = el("div", "re-bar");
    bar.setAttribute("role", "toolbar");
    bar.setAttribute("aria-label", "تنسيق نص المقال");

    /* ---------- الصف الأول ---------- */
    var row1 = el("div", "re-row");
    var styleSel = selEl("re-style", "نمط الفقرة", [["p", "نص عادي"], ["h2", "عنوان ١"], ["h3", "عنوان ٢"], ["h4", "عنوان ٣"], ["blockquote", "اقتباس"]]);
    row1.appendChild(styleSel);
    row1.appendChild(btn("bold", "عريض (Ctrl+B)", '<span class="re-b">B</span>'));
    row1.appendChild(btn("italic", "مائل (Ctrl+I)", '<span class="re-i">I</span>'));
    row1.appendChild(btn("underline", "تحته خط (Ctrl+U)", '<span class="re-u">U</span>'));
    row1.appendChild(btn("strike", "مشطوب", '<span class="re-s">S</span>'));
    row1.appendChild(btn("color", "لون الخط", '<span class="re-color" style="background:#B3261E"></span>'));
    row1.appendChild(btn("hilite", "تظليل", '<span class="re-color" style="background:#FFF2CC"></span>'));
    row1.appendChild(el("span", "re-sep"));
    row1.appendChild(btn("ul", "قائمة نقاط", ICON.bullets));
    row1.appendChild(btn("ol", "قائمة مرقمة", ICON.numbers));
    row1.appendChild(el("span", "re-sep"));
    row1.appendChild(btn("undo", "تراجع", ICON.undo));
    row1.appendChild(btn("redo", "إعادة", ICON.redo));
    var zoomWrap = el("span", "re-zoom");
    zoomWrap.innerHTML = '<button type="button" class="re-btn" data-cmd="zoomOut" aria-label="تصغير الورقة">&#8722;</button>' +
      '<b class="re-zoom-lbl">100%</b>' +
      '<button type="button" class="re-btn" data-cmd="zoomIn" aria-label="تكبير الورقة">+</button>';
    row1.appendChild(zoomWrap);
    var moreBtn = el("button", "re-btn re-btn-more", ICON.more + "<span>المزيد</span>");
    moreBtn.type = "button";
    moreBtn.setAttribute("aria-expanded", "false");
    moreBtn.setAttribute("aria-label", "بقية أدوات التنسيق");
    row1.appendChild(moreBtn);

    /* ---------- الصف الثاني ---------- */
    var row2 = el("div", "re-row re-more");
    var fontSel = selEl("re-font", "نوع الخط", FONTS);
    var sizeSel = selEl("re-size", "حجم الخط", SIZES);
    row2.appendChild(fontSel);
    row2.appendChild(sizeSel);
    row2.appendChild(el("span", "re-sep"));
    row2.appendChild(btn("justifyRight", "محاذاة لليمين", ICON.right));
    row2.appendChild(btn("justifyCenter", "توسيط", ICON.center));
    row2.appendChild(btn("justifyLeft", "محاذاة لليسار", ICON.left));
    row2.appendChild(btn("justifyFull", "ضبط", ICON.justify));
    row2.appendChild(btn("dirR", "اتجاه من اليمين", ICON.dirR));
    row2.appendChild(btn("dirL", "اتجاه من الشمال", ICON.dirL));
    row2.appendChild(el("span", "re-sep"));
    var spaceSel = selEl("re-space", "مسافة الأسطر", [["", "الأسطر"]].concat(SPACING));
    row2.appendChild(spaceSel);
    row2.appendChild(btn("table", "جدول", ICON.table));
    row2.appendChild(btn("image", "صورة", ICON.image));
    row2.appendChild(btn("link", "رابط", ICON.link));
    row2.appendChild(btn("hr", "خط فاصل", '<span style="font-size:1.1rem">&#8212;</span>'));
    row2.appendChild(el("span", "re-sep"));
    var marginSel = selEl("re-margin", "هوامش الصفحة", [["normal", "هوامش عادية"], ["narrow", "هوامش ضيقة"], ["wide", "هوامش واسعة"]]);
    row2.appendChild(marginSel);
    row2.appendChild(btn("pagebreak", "فاصل صفحة (Ctrl+Enter)", '<span class="re-pb-ico">&#8679;&#8675;</span>'));
    row2.appendChild(btn("find", "بحث واستبدال", ICON.find));
    row2.appendChild(btn("clear", "مسح التنسيق", ICON.clear));
    row2.appendChild(el("span", "re-sep"));
    var wordBtn = btn("word", "تصدير Word (.docx)", ICON.word + "<span>Word</span>", true);
    var pdfBtn = btn("pdf", "تصدير PDF", ICON.pdf + "<span>PDF</span>", true);
    row2.appendChild(wordBtn);
    row2.appendChild(pdfBtn);

    bar.appendChild(row1);
    bar.appendChild(row2);

    var hint = el("div", "re-hint");
    hint.innerHTML = '<span class="re-stats">٠ كلمة · ٠ حرف</span>' +
      '<span class="re-pages">صفحة ١ من ١</span>' +
      '<span class="re-note-a4">A4 · عربي RTL</span>';
    bar.appendChild(hint);

    /* ---------- اللوحات ---------- */
    var panel = null;
    function closePanel() {
      if (panel && panel.parentNode) panel.parentNode.removeChild(panel);
      panel = null;
    }
    function openPanel(builder) {
      closePanel();
      panel = el("div", "re-panel");
      builder(panel);
      bar.appendChild(panel);
    }
    document.addEventListener("click", function (ev) {
      if (!panel) return;
      if (panel.contains(ev.target)) return;
      if (ev.target.closest && ev.target.closest(".re-bar")) return;
      closePanel();
    });

    function swatches(colors, onPick) {
      var wrap = el("div", "re-swatches");
      colors.forEach(function (c) {
        var b = el("button", "re-swatch" + (c === "none" ? " none" : ""));
        b.type = "button";
        if (c !== "none") b.style.background = c;
        b.setAttribute("aria-label", c === "none" ? "بدون" : c);
        b.onclick = function () { onPick(c); closePanel(); };
        wrap.appendChild(b);
      });
      return wrap;
    }

    /* ---------- الأوامر ---------- */
    bar.addEventListener("mousedown", function (ev) {
      if (ev.target.closest && ev.target.closest("button")) ev.preventDefault();
    });

    bar.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest("button[data-cmd]") : null;
      if (!b) return;
      ev.preventDefault();
      var cmd = b.getAttribute("data-cmd");
      if (cmd === "color") {
        return openPanel(function (p) {
          p.appendChild(el("h4", null, "لون الخط"));
          p.appendChild(swatches(COLORS, function (c) { exec(surface, "foreColor", c, true); }));
        });
      }
      if (cmd === "hilite") {
        return openPanel(function (p) {
          p.appendChild(el("h4", null, "تظليل النص"));
          p.appendChild(swatches(HILITES, function (c) {
            if (c === "none") {
              restoreSel(surface);
              try { document.execCommand("hiliteColor", false, "transparent"); } catch (e) {}
              afterEdit(surface);
            } else exec(surface, "hiliteColor", c, true);
          }));
        });
      }
      if (cmd === "table") {
        return openPanel(function (p) {
          p.appendChild(el("h4", null, "إدراج جدول"));
          var rows = el("input"); rows.type = "number"; rows.min = "1"; rows.max = "20"; rows.value = "3";
          var cols = el("input"); cols.type = "number"; cols.min = "1"; cols.max = "8"; cols.value = "3";
          var f1 = el("div", "re-field", "<label>عدد الصفوف</label>");
          f1.appendChild(rows);
          var f2 = el("div", "re-field", "<label>عدد الأعمدة</label>");
          f2.appendChild(cols);
          p.appendChild(f1); p.appendChild(f2);
          var go = el("button", "re-go", "إدراج");
          go.type = "button";
          go.onclick = function () { insertTable(surface, parseInt(rows.value, 10), parseInt(cols.value, 10)); closePanel(); };
          var act = el("div", "re-actions");
          act.appendChild(go);
          p.appendChild(act);
        });
      }
      if (cmd === "image") {
        return openPanel(function (p) {
          p.appendChild(el("h4", null, "إدراج صورة"));
          var url = el("input"); url.type = "text"; url.placeholder = "https://… رابط الصورة";
          var f = el("div", "re-field", "<label>رابط الصورة</label>");
          f.appendChild(url);
          p.appendChild(f);
          var act = el("div", "re-actions");
          var go = el("button", "re-go", "إدراج الرابط");
          go.type = "button";
          go.onclick = function () { insertImage(surface, url.value.trim()); closePanel(); };
          var pick = el("button", "re-go ghost", "من الجهاز");
          pick.type = "button";
          var file = el("input"); file.type = "file"; file.accept = "image/*"; file.style.display = "none";
          file.onchange = function () {
            var f0 = file.files && file.files[0];
            if (f0) uploadInlineImage(surface, f0);
            closePanel();
          };
          pick.onclick = function () { file.click(); };
          act.appendChild(go); act.appendChild(pick);
          p.appendChild(act);
          p.appendChild(file);
        });
      }
      if (cmd === "find") {
        return openPanel(function (p) {
          p.appendChild(el("h4", null, "بحث واستبدال"));
          var q = el("input"); q.type = "text"; q.placeholder = "دوّر على…";
          var r = el("input"); r.type = "text"; r.placeholder = "استبدل بـ…";
          var f1 = el("div", "re-field", "<label>النص المطلوب</label>");
          f1.appendChild(q);
          var f2 = el("div", "re-field", "<label>البديل</label>");
          f2.appendChild(r);
          p.appendChild(f1); p.appendChild(f2);
          var count = el("div", "re-count", "");
          var act = el("div", "re-actions");
          var findBtn = el("button", "re-go ghost", "عدّ النتائج");
          findBtn.type = "button";
          findBtn.onclick = function () {
            var n = countMatches(surface, q.value);
            count.textContent = n ? (n + " نتيجة") : "مفيش نتائج";
          };
          var repBtn = el("button", "re-go", "استبدال الكل");
          repBtn.type = "button";
          repBtn.onclick = function () {
            var n = replaceAll(surface, q.value, r.value);
            count.textContent = n ? ("اتغيّرت " + n + " نتيجة") : "مفيش نتائج";
          };
          act.appendChild(findBtn); act.appendChild(repBtn);
          p.appendChild(act); p.appendChild(count);
        });
      }
      if (cmd === "zoomIn") return setZoom(surface, currentZoom(surface) + 0.1);
      if (cmd === "zoomOut") return setZoom(surface, currentZoom(surface) - 0.1);
      if (cmd === "pagebreak") return pageBreak(surface);
      if (cmd === "word") return exportWord(surface);
      if (cmd === "pdf") return exportPdf();
      if (cmd === "dirR") return exec(surface, "dir", "rtl");
      if (cmd === "dirL") return exec(surface, "dir", "ltr");
      if (cmd === "ul") return exec(surface, "insertUnorderedList");
      if (cmd === "ol") return exec(surface, "insertOrderedList");
      if (cmd === "hr") return exec(surface, "insertHorizontalRule");
      if (cmd === "undo") return exec(surface, "undo");
      if (cmd === "redo") return exec(surface, "redo");
      if (cmd === "clear") {
        restoreSel(surface);
        try { document.execCommand("removeFormat"); } catch (e) {}
        try { document.execCommand("formatBlock", false, "p"); } catch (e) {}
        afterEdit(surface);
        return;
      }
      if (cmd === "link") return doLink(surface);
      if (/^justify/.test(cmd)) return exec(surface, cmd);
      return exec(surface, cmd);
    });

    styleSel.addEventListener("change", function () { exec(surface, "formatBlock", styleSel.value); });
    fontSel.addEventListener("change", function () {
      if (!fontSel.value) return;
      exec(surface, "fontName", fontSel.value, true);
      fontSel.value = "";
    });
    sizeSel.addEventListener("change", function () {
      setSize(surface, sizeSel.value);
      sizeSel.value = "";
    });
    marginSel.addEventListener("change", function () { setMargins(surface, marginSel.value); });
    spaceSel.addEventListener("change", function () {
      if (!spaceSel.value) return;
      setSpacing(surface, spaceSel.value);
      spaceSel.value = "";
    });
    moreBtn.addEventListener("click", function (ev) {
      ev.preventDefault();
      var open = row2.classList.toggle("show");
      moreBtn.setAttribute("aria-expanded", open ? "true" : "false");
      closePanel();
    });

    function doLink(surface) {
      restoreSel(surface);
      var sel = window.getSelection();
      var collapsed = !sel || sel.isCollapsed;
      var answer = window.prompt("رابط الويب (مثال: https://medadlegal.github.io/book/)", "https://");
      if (answer === null) return;
      var url = String(answer).trim();
      if (!url || url === "https://" || url === "http://") {
        try { document.execCommand("unlink"); } catch (e) {}
        afterEdit(surface);
        return;
      }
      if (!/^(https?:\/\/|mailto:|\/)/i.test(url)) url = "https://" + url;
      if (collapsed) {
        try { document.execCommand("insertHTML", false, '<a href="' + esc(url) + '">' + esc(url) + "</a>"); } catch (e) {}
      } else {
        try { document.execCommand("createLink", false, url); } catch (e) {}
      }
      afterEdit(surface);
    }

    surface.__rePanelClose = closePanel;
    return bar;
  }

  /* ------------------------------------------------- زووم / هوامش / صفحات */
  var MARGINS = { normal: "1.5cm 1.4cm", narrow: "1cm 1cm", wide: "2.5cm 2cm" };
  var PRINT_MARGINS = { normal: "1.5cm 1.4cm", narrow: "1cm 1cm", wide: "2.5cm 2cm" };

  function currentZoom(surface) {
    var paper = surface.closest ? surface.closest(".re-paper") : null;
    var z = paper ? parseFloat(paper.style.zoom || "1") : 1;
    return isFinite(z) && z > 0 ? z : 1;
  }

  function setZoom(surface, z) {
    var paper = surface.closest ? surface.closest(".re-paper") : null;
    if (!paper) return;
    z = Math.max(0.5, Math.min(2, Math.round(z * 10) / 10));
    paper.style.zoom = String(z);
    var lbl = paper.closest(".re-wrap").querySelector(".re-zoom-lbl");
    if (lbl) lbl.textContent = Math.round(z * 100) + "%";
    updateStats(surface);
  }

  function setMargins(surface, key) {
    var paper = surface.closest ? surface.closest(".re-paper") : null;
    if (!paper || !MARGINS[key]) return;
    paper.style.padding = MARGINS[key];
    paper.setAttribute("data-margins", key);
    try { localStorage.setItem("medad-re-margins", key); } catch (e) {}
    var st = document.getElementById("re-print-margins");
    if (!st) {
      st = document.createElement("style");
      st.id = "re-print-margins";
      document.head.appendChild(st);
    }
    st.textContent = "@media print{@page{size:A4;margin:" + PRINT_MARGINS[key] + "}}";
    paintRuler(surface);
    updateStats(surface);
  }

  function paintRuler(surface) {
    var paper = surface.closest ? surface.closest(".re-paper") : null;
    if (!paper) return;
    var ruler = paper.parentNode ? paper.parentNode.querySelector(".re-ruler") : null;
    if (!ruler) return;
    var w = paper.getBoundingClientRect().width || 1;
    var pad = parseFloat(window.getComputedStyle(paper).paddingRight) || 0;
    var startPct = Math.max(0, Math.min(45, (pad / w) * 100));
    ruler.style.setProperty("--re-margin-start", startPct + "%");
    ruler.style.setProperty("--re-margin-end", startPct + "%");
    var ticks = "";
    for (var cm = 0; cm <= 21; cm++) {
      var pct = (cm / 21) * 100;
      ticks += '<i style="right:' + pct.toFixed(2) + '%" class="' + (cm % 5 === 0 ? "big" : "") + '"></i>';
      if (cm % 5 === 0) ticks += '<span style="right:' + pct.toFixed(2) + '%">' + cm + "</span>";
    }
    ruler.innerHTML = ticks;
  }

  function pageBreak(surface) {
    exec(surface, "insertHTML", '<div class="re-pagebreak" contenteditable="false"></div><p><br></p>');
  }

  function updateStats(surface) {
    var wrap = surface.closest ? surface.closest(".re-wrap") : null;
    if (!wrap) return;
    var text = (surface.textContent || "").replace(/\s+/g, " ").trim();
    var words = text ? text.split(" ").length : 0;
    var chars = text.length;
    var stats = wrap.querySelector(".re-stats");
    if (stats) stats.textContent = words.toLocaleString("ar-EG") + " كلمة · " + chars.toLocaleString("ar-EG") + " حرف";
    var pagesEl = wrap.querySelector(".re-pages");
    if (pagesEl) {
      var paper = wrap.querySelector(".re-paper");
      var pad = paper ? (parseFloat(window.getComputedStyle(paper).paddingTop) || 0) * 2 : 0;
      var pageH = Math.max(400, (29.7 * 96 / 2.54) - pad);
      var breaks = surface.querySelectorAll(".re-pagebreak").length;
      var pages = Math.max(1, Math.ceil(surface.scrollHeight / pageH) + breaks);
      var cur = 1 + breaks;
      try {
        var sel = window.getSelection();
        if (sel && sel.rangeCount && surface.contains(sel.anchorNode)) {
          var r = sel.getRangeAt(0).cloneRange();
          r.collapse(true);
          var rect = r.getClientRects()[0];
          if (rect) {
            var top = rect.top - surface.getBoundingClientRect().top + (surface.scrollTop || 0);
            var before = 0;
            Array.prototype.forEach.call(surface.querySelectorAll(".re-pagebreak"), function (b) {
              if (b.getBoundingClientRect().top < rect.top) before++;
            });
            cur = before + Math.max(1, Math.ceil((top - before * pageH) / pageH));
            cur = Math.min(pages, Math.max(1, cur));
          }
        }
      } catch (e) {}
      pagesEl.textContent = "صفحة " + cur.toLocaleString("ar-EG") + " من " + pages.toLocaleString("ar-EG");
    }
  }

  /* --------------------------------------------- شريط عائم للصور والجداول */
  var floater = null;
  function closeFloater() {
    if (floater && floater.parentNode) floater.parentNode.removeChild(floater);
    floater = null;
  }
  function showFloater(surface, target) {
    closeFloater();
    var box = document.createElement("div");
    box.className = "re-float";
    if (target.tagName === "IMG") {
      var pct = parseInt(target.getAttribute("data-re-width") || "100", 10);
      box.innerHTML = '<b>حجم الصورة</b>' +
        '<input type="range" min="20" max="100" step="5" value="' + pct + '" aria-label="عرض الصورة">' +
        '<span class="re-float-val">' + pct + "%</span>" +
        '<button type="button" data-act="del">حذف</button>';
      var range = box.querySelector("input");
      var val = box.querySelector(".re-float-val");
      range.addEventListener("input", function () {
        target.setAttribute("data-re-width", range.value);
        target.style.width = range.value + "%";
        target.style.height = "auto";
        val.textContent = range.value + "%";
        push(surface);
      });
    } else {
      box.innerHTML = '<b>الجدول</b>' +
        '<button type="button" data-act="row+">+ صف</button>' +
        '<button type="button" data-act="row-">- صف</button>' +
        '<button type="button" data-act="col+">+ عمود</button>' +
        '<button type="button" data-act="col-">- عمود</button>' +
        '<button type="button" data-act="del">حذف</button>';
    }
    box.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest("button[data-act]") : null;
      if (!b) return;
      ev.preventDefault();
      var act = b.getAttribute("data-act");
      if (act === "del") { target.remove(); closeFloater(); push(surface); return; }
      var table = target.tagName === "TABLE" ? target : (target.closest ? target.closest("table") : null);
      if (!table) return;
      if (act === "row+") {
        var last = table.rows[table.rows.length - 1];
        var tr = table.insertRow(-1);
        for (var i = 0; i < last.cells.length; i++) {
          var td = tr.insertCell(-1);
          td.style.cssText = last.cells[i].style.cssText || "border:1px solid #D9CDB8;padding:7px 9px;text-align:start";
          td.innerHTML = "<br>";
        }
      } else if (act === "row-" && table.rows.length > 1) {
        table.deleteRow(-1);
      } else if (act === "col+") {
        Array.prototype.forEach.call(table.rows, function (row) {
          var c = row.insertCell(-1);
          c.style.cssText = "border:1px solid #D9CDB8;padding:7px 9px;text-align:start";
          c.innerHTML = "<br>";
        });
      } else if (act === "col-" && table.rows[0] && table.rows[0].cells.length > 1) {
        Array.prototype.forEach.call(table.rows, function (row) {
          if (row.cells.length > 1) row.deleteCell(-1);
        });
      }
      push(surface);
      showFloater(surface, table);
    });
    document.body.appendChild(box);
    var rect = target.getBoundingClientRect();
    var top = Math.max(70, rect.top - 8);
    box.style.top = Math.round(top) + "px";
    box.style.left = "50%";
    box.style.transform = "translateX(-50%)";
    floater = box;
  }

  /* ---------------------------------------------------------- التركيب */
  function upgrade(ta) {
    if (!ta || ta.__reReady) return;
    if ((ta.getAttribute("name") || "") !== "body_ar") return;
    ta.__reReady = true;
    ta.setAttribute("data-re-done", "1");

    var wrap = el("div", "re-wrap");
    var desk = el("div", "re-desk");
    var paper = el("div", "re-paper");
    var title = el("div", "re-doc-title");
    title.setAttribute("contenteditable", "false");
    title.setAttribute("aria-hidden", "true");
    var surface = el("div", "re-surface");
    surface.setAttribute("contenteditable", "true");
    surface.setAttribute("role", "textbox");
    surface.setAttribute("aria-multiline", "true");
    surface.setAttribute("aria-label", "نص المقال");
    surface.setAttribute("dir", "rtl");
    surface.setAttribute("data-re-ph", PH);
    surface.innerHTML = ta.value || "";

    paper.appendChild(title);
    paper.appendChild(surface);
    var ruler = el("div", "re-ruler");
    ruler.setAttribute("aria-hidden", "true");
    desk.appendChild(ruler);
    desk.appendChild(paper);
    wrap.appendChild(desk);

    var bar = buildBar(surface);
    wrap.insertBefore(bar, desk);

    ta.style.display = "none";
    var label = ta.closest ? ta.closest("label") : null;
    if (label && label.parentNode) label.parentNode.insertBefore(wrap, label.nextSibling);
    else if (ta.parentNode) ta.parentNode.insertBefore(wrap, ta.nextSibling);

    ta.__reSurface = surface;
    surface.__reTarget = ta;
    surface.__reBar = bar;
    surface.__reTitle = title;
    surface.__reForm = ta.form || (ta.closest ? ta.closest("form") : null);

    // عنوان الورقة يتبع خانة العنوان في الفورم
    var form = surface.__reForm;
    function syncTitle() {
      var input = form ? form.querySelector('[name="title_ar"]') : null;
      var t = input ? String(input.value || "").trim() : "";
      if (title.textContent !== t) title.textContent = t;
    }
    if (form) {
      form.addEventListener("input", function (ev) {
        if (ev.target && (ev.target.name === "title_ar" || ev.target.name === "title_en")) syncTitle();
        if (ev.target === ta) return;
        if (surface.innerHTML !== (ta.value || "")) {
          surface.innerHTML = ta.value || "";
          markEmpty(surface);
        }
      });
      syncTitle();
    }

    // شريط التنسيق يثبت تحت هيدر الصفحة/شريط التطبيق
    function setTop() {
      // every sticky/fixed bar parked at the top adds up (app bar, then the
      // search bar under it): the toolbar goes below the lowest of them, not
      // under the first one it meets.
      var top = 0;
      var candidates = [".adm-appbar", ".adm-srch", "body:not(.adm-app) header"];
      for (var i = 0; i < candidates.length; i++) {
        var nodes = document.querySelectorAll(candidates[i]);
        for (var j = 0; j < nodes.length; j++) {
          var node = nodes[j];
          var cs = window.getComputedStyle(node);
          if (cs.position !== "sticky" && cs.position !== "fixed") continue;
          var r = node.getBoundingClientRect();
          if (r.height > 0 && r.top < 200 && r.bottom > top) top = r.bottom;
        }
      }
      wrap.style.setProperty("--re-top", Math.round(top) + "px");
    }
    var topTimer = null;
    window.addEventListener("scroll", function () {
      if (topTimer) return;
      topTimer = setTimeout(function () { topTimer = null; setTop(); }, 150);
    }, { passive: true });
    setTop();
    // the dashboard mounts its bars after the editor: keep measuring for a few
    // seconds so the toolbar never ends up under a bar that appeared late
    var topTries = 0;
    var topTick = setInterval(function () {
      setTop();
      if (++topTries > 12) clearInterval(topTick);
    }, 700);
    window.addEventListener("resize", setTop);
    window.addEventListener("orientationchange", setTop);

    try { document.execCommand("defaultParagraphSeparator", false, "p"); } catch (e) {}
    surface.addEventListener("focus", function () {
      try { document.execCommand("defaultParagraphSeparator", false, "p"); } catch (e) {}
    });
    surface.addEventListener("input", function () { afterEdit(surface); });
    surface.addEventListener("keyup", function () { syncStates(surface); });
    surface.addEventListener("mouseup", function () { syncStates(surface); });
    surface.addEventListener("blur", function () { push(surface); });
    surface.addEventListener("paste", function (ev) {
      var cd = ev.clipboardData || window.clipboardData;
      if (!cd) return;
      ev.preventDefault();
      var html = "";
      var text = "";
      try { html = cd.getData("text/html") || ""; } catch (e) {}
      try { text = cd.getData("text/plain") || ""; } catch (e) {}
      var clean = html ? cleanPasted(html) : "";
      if (clean) {
        try { document.execCommand("insertHTML", false, clean); } catch (e) {}
      } else if (text) {
        try { document.execCommand("insertText", false, text); } catch (e) {}
      }
      afterEdit(surface);
    });

    var savedMargins = "normal";
    try { savedMargins = localStorage.getItem("medad-re-margins") || "normal"; } catch (e) {}
    setMargins(surface, savedMargins);
    var marginSel2 = wrap.querySelector(".re-margin");
    if (marginSel2) marginSel2.value = savedMargins;
    setTimeout(function () { paintRuler(surface); updateStats(surface); }, 60);

    // الضغط على صورة أو جدول يفتح شريط تحكم عائم
    surface.addEventListener("click", function (ev) {
      var t = ev.target;
      if (t && t.tagName === "IMG") { showFloater(surface, t); return; }
      var table = t && t.closest ? t.closest("table") : null;
      if (table && surface.contains(table)) { showFloater(surface, table); return; }
      closeFloater();
    });
    document.addEventListener("click", function (ev) {
      if (floater && !floater.contains(ev.target) && !(ev.target.tagName === "IMG") && !(ev.target.closest && ev.target.closest("table"))) closeFloater();
    });

    // اختصارات الكيبورد
    document.addEventListener("keydown", function (ev) {
      if (!surface.contains(document.activeElement) && document.activeElement !== surface) return;
      var mod = ev.ctrlKey || ev.metaKey;
      if (mod && ev.key === "Enter") { ev.preventDefault(); pageBreak(surface); return; }
      if (mod && (ev.key === "s" || ev.key === "S")) {
        ev.preventDefault();
        var f2 = surface.__reForm;
        var submit = f2 ? f2.querySelector('button[type="submit"]') : null;
        if (submit) submit.click();
        return;
      }
      if (mod && (ev.key === "f" || ev.key === "F")) {
        ev.preventDefault();
        var findBtn = bar.querySelector('[data-cmd="find"]');
        if (findBtn) findBtn.click();
        return;
      }
    });

    // عدّاد الكلمات والصفحات
    var statTimer = null;
    surface.addEventListener("input", function () {
      clearTimeout(statTimer);
      statTimer = setTimeout(function () { updateStats(surface); }, 250);
    });
    document.addEventListener("selectionchange", function () {
      clearTimeout(statTimer);
      statTimer = setTimeout(function () { updateStats(surface); }, 200);
    });
    window.addEventListener("resize", function () { paintRuler(surface); });

    markEmpty(surface);
    syncStates(surface);
  }

  /* --------------------------------------- التشغيل مع كل رسم للوحة التحكم */
  function scan(root) {
    var list = (root || document).querySelectorAll('textarea[name="body_ar"]');
    Array.prototype.forEach.call(list, function (ta) {
      var field = ta.closest(".adm-field") || ta.closest("label") || ta.parentNode;
      if (field && !field.__reHinted) {
        field.__reHinted = true;
        var oldBar = field.querySelector(".adm-toolbar");
        if (oldBar) oldBar.remove();
        var hint = field.querySelector(".adm-hint");
        if (hint) hint.textContent = "محرر زي الورد: تكتب وتشوف الشكل النهائي. الأزرار فوق للعناوين والقوايم والجداول والصور.";
      }
      upgrade(ta);
    });
  }

  function boot() {
    scan(document);
    var pending = null;
    var mo = new MutationObserver(function () {
      if (pending) return;
      pending = setTimeout(function () { pending = null; scan(document); }, 80);
    });
    mo.observe(document.body, { childList: true, subtree: true });
    var tries = 0;
    var t = setInterval(function () {
      if (document.querySelector('textarea[name="body_ar"]:not([data-re-done])')) {
        scan(document);
      } else if (++tries > 60) {
        clearInterval(t);
      }
    }, 500);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
