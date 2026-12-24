/* مِداد — بلوك الفيديو في صفحة المقال
   Click-to-play YouTube block: only the thumbnail image loads with the page.
   The YouTube player (privacy-enhanced youtube-nocookie.com) is created after
   the reader presses play, so the block adds no third-party JS or cookies on load.

   Usage on an article page, at the top of the article under the title:
     <div class="avideo" data-yt="VIDEO_ID" data-title="عنوان الفيديو"></div>
     <script src="/assets/avideo.js" defer></script>

   data-yt takes a bare video ID, youtu.be/ID, watch?v=ID, embed/ID or shorts/ID.
   With data-yt empty the block renders nothing at all and nothing is requested. */
(function () {
  "use strict";
  var blocks = document.querySelectorAll(".avideo");
  if (!blocks.length) { return; }

  var CSS = [
    ".avideo{margin:0 0 36px}",
    ".avideo .avwrap{position:relative;aspect-ratio:16/9;overflow:hidden;border-radius:6px;border:1px solid var(--line);background:#321923}",
    ".avideo .avposter{position:absolute;inset:0;width:100%;height:100%;padding:0;margin:0;border:0;background:#321923;cursor:pointer;display:block}",
    ".avideo .avposter img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}",
    ".avideo .avposter::after{content:\"\";position:absolute;inset:0;background:linear-gradient(180deg,rgba(50,25,35,.08),rgba(50,25,35,.42))}",
    ".avideo .avplay{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:74px;height:74px;border-radius:50%;background:rgba(50,25,35,.72);border:2px solid #B18A55;color:#B18A55;display:flex;align-items:center;justify-content:center;font-size:26px;line-height:1;padding-inline-start:5px;z-index:2;transition:background .2s,color .2s}",
    ".avideo .avposter:hover .avplay,.avideo .avposter:focus-visible .avplay{background:#B18A55;color:#321923}",
    ".avideo iframe{position:absolute;inset:0;width:100%;height:100%;border:0}",
    ".avideo .avmeta{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;justify-content:space-between;margin:10px 0 0;font-size:.875rem;color:var(--ink-soft)}",
    ".avideo .avlabel{color:var(--gold-text,#B18A55);font-weight:600}",
    "@media(max-width:560px){.avideo .avplay{top:auto;left:14px;bottom:14%;transform:none;width:52px;height:52px;font-size:20px;padding-inline-start:3px}}"
  ].join("");

  var styled = false;
  function ensureCSS() {
    if (styled) { return; }
    styled = true;
    var style = document.createElement("style");
    style.textContent = CSS;
    document.head.appendChild(style);
  }

  function videoId(raw) {
    var v = (raw || "").trim();
    if (!v) { return ""; }
    var m = v.match(/(?:youtu\.be\/|[?&]v=|embed\/|shorts\/|live\/)([A-Za-z0-9_-]{11})/);
    if (m) { return m[1]; }
    return /^[A-Za-z0-9_-]{11}$/.test(v) ? v : "";
  }

  function build(el) {
    var id = videoId(el.getAttribute("data-yt"));
    if (!id) {
      if (el.parentNode) { el.parentNode.removeChild(el); }
      return;
    }
    ensureCSS();
    var title = el.getAttribute("data-title") || document.title;

    var wrap = document.createElement("div");
    wrap.className = "avwrap";

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "avposter";
    btn.setAttribute("aria-label", "تشغيل الفيديو");

    var img = document.createElement("img");
    img.src = "https://i.ytimg.com/vi/" + id + "/maxresdefault.jpg";
    img.alt = title;
    img.loading = "lazy";
    img.decoding = "async";
    img.width = 1280;
    img.height = 720;
    img.addEventListener("error", function () {
      if (img.getAttribute("data-fallback")) { img.parentNode.removeChild(img); return; }
      img.setAttribute("data-fallback", "1");
      img.src = "https://i.ytimg.com/vi/" + id + "/hqdefault.jpg";
    });

    var play = document.createElement("span");
    play.className = "avplay";
    play.setAttribute("aria-hidden", "true");
    play.textContent = "\u25B6";

    btn.appendChild(img);
    btn.appendChild(play);

    btn.addEventListener("click", function () {
      var frame = document.createElement("iframe");
      frame.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&playsinline=1&rel=0";
      frame.title = title;
      frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
      frame.setAttribute("allowfullscreen", "");
      frame.referrerPolicy = "strict-origin-when-cross-origin";
      wrap.replaceChild(frame, btn);
      frame.focus();
    });

    wrap.appendChild(btn);

    var meta = document.createElement("p");
    meta.className = "avmeta";
    var label = document.createElement("span");
    label.className = "avlabel";
    label.textContent = "شاهد الشرح بالفيديو";
    var link = document.createElement("a");
    link.href = "https://www.youtube.com/watch?v=" + id;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "مشاهدة على يوتيوب";
    meta.appendChild(label);
    meta.appendChild(link);

    el.appendChild(wrap);
    el.appendChild(meta);
  }

  for (var i = 0; i < blocks.length; i++) { build(blocks[i]); }
})();
