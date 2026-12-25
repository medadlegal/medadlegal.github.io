/* مِداد — بلوك الفيديو في المقال
   Click-to-play عبر lite-youtube-embed (مكتبة مستضافة محليًا في assets/vendor/).
   الصفحة بتحمّل صورة الغلاف بس؛ مشغّل يوتيوب (youtube-nocookie) بيتعمل بعد الضغط،
   فمفيش أي سكربت أو كوكيز من طرف تالت وقت التحميل.

   الاستخدام في صفحة مقال:
     <div class="avideo" data-yt="VIDEO_ID" data-title="عنوان الفيديو"></div>
     <script src="/assets/avideo.js" defer></script>

   data-yt يقبل ID مباشر، youtu.be/ID، watch?v=ID، embed/ID أو shorts/ID.
   لو data-yt فاضي، البلوك بيتشال خالص ومفيش أي طلب شبكة. */
(function () {
  "use strict";
  var blocks = document.querySelectorAll(".avideo");
  if (!blocks.length) { return; }

  var BASE = "/assets/vendor/";
  var assetsLoaded = false;

  function loadAssets() {
    if (assetsLoaded) { return; }
    assetsLoaded = true;
    var link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = BASE + "lite-yt-embed.css?v=1";
    document.head.appendChild(link);
    var script = document.createElement("script");
    script.src = BASE + "lite-yt-embed.js?v=1";
    script.defer = true;
    document.head.appendChild(script);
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
    loadAssets();
    var title = el.getAttribute("data-title") || document.title;

    var yt = document.createElement("lite-youtube");
    yt.setAttribute("videoid", id);
    yt.setAttribute("title", title);
    yt.setAttribute("playlabel", "تشغيل الفيديو");
    yt.setAttribute("params", "rel=0&playsinline=1");
    el.appendChild(yt);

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
    el.appendChild(meta);
  }

  for (var i = 0; i < blocks.length; i++) { build(blocks[i]); }
})();
