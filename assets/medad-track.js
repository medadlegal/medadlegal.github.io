/* MEDAD page counter.
   One first-party page view per session per page, sent to the site's own
   Supabase function that feeds the admin dashboard. No cookies, no third-party
   service, no identifier of the visitor is stored in the browser.
   Loaded with defer so it never blocks the page. */
(function () {
  try {
    if (navigator.webdriver) return;
    if (localStorage.getItem("medad-sb-auth")) return; /* the admin's own visits do not count */
    var path = location.pathname.replace(/index\.html$/, "").replace(/^\/+|\/+$/g, "").replace(/\.html$/, "");
    var key;
    if (!path) key = "home";
    else if (/^articles\/[^/]+$/.test(path)) key = "article/" + path.split("/")[1];
    else if (path === "articles") key = "journal";
    else key = path;
    if (key.length > 60) key = key.slice(0, 60);
    var seen = "medad-view-" + key;
    if (sessionStorage.getItem(seen)) return;
    sessionStorage.setItem(seen, "1");

    var ua = navigator.userAgent;
    var device = /iPad|Tablet/i.test(ua) ? "\u062a\u0627\u0628\u0644\u062a" : (/Mobile|Android|iPhone/i.test(ua) ? "\u0645\u0648\u0628\u0627\u064a\u0644" : "\u0643\u0645\u0628\u064a\u0648\u062a\u0631");
    var browser = /Edg\//.test(ua) ? "Edge" : (/OPR\//.test(ua) ? "Opera" : (/SamsungBrowser/.test(ua) ? "Samsung Internet" : (/Firefox/.test(ua) ? "Firefox" : (/Chrome\//.test(ua) ? "Chrome" : (/Safari\//.test(ua) ? "Safari" : "\u0623\u062e\u0631\u0649")))));
    var tz = "";
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
    var city = null, cc = "";
    try { if (tz.indexOf("/") > -1) city = tz.split("/")[1].replace(/_/g, " "); } catch (e) {}
    try { var m = (navigator.language || "").match(/-([A-Za-z]{2})\b/); if (m) cc = m[1].toUpperCase(); } catch (e) {}
    var country = null;
    try { if (cc) country = new Intl.DisplayNames(["ar"], { type: "region" }).of(cc); } catch (e) {}

    var ref = "\u0645\u0628\u0627\u0634\u0631";
    try {
      var h = document.referrer ? new URL(document.referrer).hostname : "";
      if (h && h !== location.hostname) {
        if (/google\./.test(h)) ref = "\u0628\u062d\u062b \u062c\u0648\u062c\u0644";
        else if (/facebook\.|fb\./.test(h)) ref = "\u0641\u064a\u0633\u0628\u0648\u0643";
        else if (/instagram\./.test(h)) ref = "\u0625\u0646\u0633\u062a\u062c\u0631\u0627\u0645";
        else if (/tiktok\./.test(h)) ref = "\u062a\u064a\u0643 \u062a\u0648\u0643";
        else if (/t\.co|twitter\.|x\.com/.test(h)) ref = "\u0625\u0643\u0633";
        else if (/youtube\.|youtu\.be/.test(h)) ref = "\u064a\u0648\u062a\u064a\u0648\u0628";
        else if (/whatsapp\./.test(h)) ref = "\u0648\u0627\u062a\u0633\u0627\u0628";
        else if (/linkedin\./.test(h)) ref = "\u0644\u064a\u0646\u0643\u062f\u0625\u0646";
        else if (/t\.me|telegram\./.test(h)) ref = "\u062a\u064a\u0644\u064a\u062c\u0631\u0627\u0645";
        else ref = h.slice(0, 60);
      }
    } catch (e) {}

    var URL_BASE = "https://xwkyiuuxccdrnipveoto.supabase.co";
    var KEY = "sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR";
    var body = JSON.stringify({ country: country, city: city, tz: tz, device: device, browser: browser, page: key, referrer: ref });
    var opts = { method: "POST", headers: { apikey: KEY, Authorization: "Bearer " + KEY, "Content-Type": "application/json" }, body: body, keepalive: true };
    fetch(URL_BASE + "/functions/v1/record-visit", opts).catch(function () {});

    /* عدّاد ضغطات واتساب: كل ضغطة على أي لينك واتساب بتتسجل كزيارة للصفحة نفسها + "/واتساب" */
    var waSent = false;
    document.addEventListener("click", function (e) {
      var a = e.target && e.target.closest ? e.target.closest('a[href*="wa.me"]') : null;
      if (!a || waSent) return;
      waSent = true;
      try {
        var wbody = JSON.stringify({ country: country, city: city, tz: tz, device: device, browser: browser, page: (key + " / واتساب").slice(0, 80), referrer: ref });
        fetch(URL_BASE + "/functions/v1/record-visit", { method: "POST", headers: { apikey: KEY, Authorization: "Bearer " + KEY, "Content-Type": "application/json" }, body: wbody, keepalive: true }).catch(function () {});
      } catch (e2) {}
    }, true);
  } catch (e) {}
})();
