/* MEDAD mobile drawer — builds one drawer on every page (old pages, new pages, articles).
   Replaces the old #navLinks panel and the older #mhDrawer block. */
(function () {
  /* The drawer mirrors the site header (#navLinks) so there is one menu, not two.
     The fallback list only applies if a page has no header for some reason. */
  var FALLBACK = [
    ["/", "\u0627\u0644\u0631\u0626\u064a\u0633\u064a\u0629"],
    ["/library/search/", "\u0628\u062d\u062b"],
    ["/legal/", "\u0645\u062c\u0627\u0644\u0627\u062a \u0627\u0644\u0639\u0645\u0644"],
    ["/tools/", "\u0627\u0644\u0623\u062f\u0648\u0627\u062a"],
    ["/situations/", "\u0627\u0639\u0631\u0641 \u0645\u0648\u0642\u0641\u0643"],
    ["/articles/", "\u0627\u0644\u0645\u0642\u0627\u0644\u0627\u062a"],
    ["/videos/", "\u0627\u0644\u0641\u064a\u062f\u064a\u0648\u0647\u0627\u062a"],
    ["/about/", "\u0639\u0646 \u0645\u0650\u062f\u0627\u062f"],
    ["/founder/", "\u0627\u0644\u0645\u0624\u0633\u0633"],
    ["/contact/", "\u062a\u0648\u0627\u0635\u0644"]
  ];
  var ITEMS = (function () {
    var nav = document.getElementById("navLinks");
    if (!nav) return FALLBACK;
    var out = [];
    Array.prototype.forEach.call(nav.querySelectorAll("a[href]"), function (a) {
      out.push([a.getAttribute("href"), (a.textContent || "").trim()]);
    });
    return out.length ? out : FALLBACK;
  })();
  var WA = "https://wa.me/201035718878?text=" + encodeURIComponent("\u0627\u0644\u0633\u0644\u0627\u0645 \u0639\u0644\u064a\u0643\u0645\u060c \u0623\u0631\u063a\u0628 \u0641\u064a \u0627\u0633\u062a\u0634\u0627\u0631\u0629 \u0642\u0627\u0646\u0648\u0646\u064a\u0629 \u0639\u0628\u0631 \u0645\u0650\u062f\u0627\u062f \u0644\u0644\u0645\u062d\u0627\u0645\u0627\u0629.");
  var TEL = "tel:+201035718878";

  /* remove the previous drawer implementations so only one exists */
  ["mhDrawer", "mhOverlay"].forEach(function (id) {
    var n = document.getElementById(id);
    if (n && n.parentNode) n.parentNode.removeChild(n);
  });

  /* الشعار ثابت: مفيش حركة على الختم (لا دوران ولا انتقال عند الهوفر أو السكرول)،
     ومقاسه مضبوط عشان يبان حاد ومقروء على الموبايل والديسكتوب. */
  if (!document.getElementById("md-seal-static")) {
    var sealCss =
      "html.lx-home[data-theme] body header .container.nav .brand .brand-seal," +
      "html.hd-luxe[data-theme] body header .container.nav .brand .brand-seal," +
      "html body header .container.nav .brand .brand-seal," +
      "html body header .brand-seal{width:38px!important;height:38px!important;min-width:38px!important;max-width:none!important;transition:none!important;animation:none!important;transform:none!important}" +
      "@media(min-width:900px){html.lx-home[data-theme] body header .container.nav .brand .brand-seal," +
      "html.hd-luxe[data-theme] body header .container.nav .brand .brand-seal," +
      "html body header .container.nav .brand .brand-seal," +
      "html body header .brand-seal{width:46px!important;height:46px!important;min-width:46px!important}}" +
      "html body footer .brand img,html body .md-brand img,html body .hero-seal{transition:none!important;animation:none!important;transform:none!important}" +
      "html body::before{animation:none!important;transform:none!important}";
    var st = document.createElement("style");
    st.id = "md-seal-static";
    st.appendChild(document.createTextNode(sealCss));
    (document.head || document.documentElement).appendChild(st);
  }

  var isCurrent = function (href) {
    var p = location.pathname;
    if (href === "/") return p === "/" || p === "/index.html";
    return p.indexOf(href) === 0;
  };

  var rows = ITEMS.map(function (it) {
    var a = document.createElement("a");
    a.className = "md-row";
    a.href = it[0];
    a.textContent = it[1];
    if (isCurrent(it[0])) a.setAttribute("aria-current", "page");
    return a;
  });

  var themeRow = document.createElement("button");
  themeRow.type = "button";
  themeRow.className = "md-row md-theme";
  themeRow.setAttribute("aria-label", "\u062a\u0628\u062f\u064a\u0644 \u0627\u0644\u0648\u0636\u0639 \u0627\u0644\u0644\u064a\u0644\u064a \u0648\u0627\u0644\u0635\u0628\u0627\u062d\u064a");
  var themeLabel = document.createElement("span");
  themeLabel.textContent = "\u0627\u0644\u0648\u0636\u0639 \u0627\u0644\u0644\u064a\u0644\u064a";
  var sw = document.createElement("span");
  sw.className = "md-switch";
  sw.setAttribute("aria-hidden", "true");
  themeRow.appendChild(themeLabel);
  themeRow.appendChild(sw);

  var list = document.createElement("nav");
  list.className = "md-list";
  list.setAttribute("aria-label", "\u0627\u0644\u062a\u0646\u0642\u0644 \u0627\u0644\u0631\u0626\u064a\u0633\u064a");
  rows.forEach(function (r) { list.appendChild(r); });
  list.appendChild(themeRow);

  var head = document.createElement("div");
  head.className = "md-head";
  head.innerHTML =
    '<a class="md-brand" href="/" aria-label="\u0645\u0650\u062f\u0627\u062f \u0644\u0644\u0645\u062d\u0627\u0645\u0627\u0629 \u2014 \u0627\u0644\u0631\u0626\u064a\u0633\u064a\u0629"><img class="seal-gold" src="/assets/seal-44.png" srcset="/assets/seal-44.png 1x, /assets/seal-88.png 2x, /assets/seal-132.png 3x" sizes="30px" alt="" width="30" height="30" decoding="async"><img class="seal-ink" src="/assets/seal-ink-44.png" srcset="/assets/seal-ink-44.png 1x, /assets/seal-ink-88.png 2x, /assets/seal-ink-132.png 3x" sizes="30px" alt="" width="30" height="30" decoding="async"><b>MAHMOUD HESHAM</b></a>' +
    '<button class="md-close" type="button" aria-label="\u0625\u063a\u0644\u0627\u0642 \u0627\u0644\u0642\u0627\u0626\u0645\u0629">&times;</button>';

  var foot = document.createElement("div");
  foot.className = "md-foot";
  foot.innerHTML =
    '<div class="md-actions">' +
    '<a class="md-btn" href="' + WA + '" target="_blank" rel="noopener"><svg class="lu" aria-hidden="true"><use href="/assets/lucide-sprite.svg#message-circle"/></svg>\u0648\u0627\u062a\u0633\u0627\u0628</a>' +
    '<a class="md-btn" href="' + TEL + '"><svg class="lu" aria-hidden="true"><use href="/assets/lucide-sprite.svg#phone"/></svg>\u0644\u0644\u0627\u062a\u0635\u0627\u0644</a>' +
    '</div><p class="md-hours"><span>\u0627\u0644\u0633\u0628\u062a \u2013 \u0627\u0644\u062e\u0645\u064a\u0633 10 \u0635 \u2013 6 \u0645</span><span>\u0627\u0644\u062c\u0645\u0639\u0629 5 \u2013 10 \u0645</span></p>';

  var drawer = document.createElement("aside");
  drawer.className = "md-drawer";
  drawer.id = "medadDrawer";
  drawer.setAttribute("data-open", "false");
  drawer.setAttribute("aria-hidden", "true");
  try { drawer.inert = true; } catch (e) {}
  drawer.setAttribute("aria-label", "\u0642\u0627\u0626\u0645\u0629 \u0627\u0644\u062a\u0646\u0642\u0644");
  drawer.appendChild(head);
  drawer.appendChild(list);
  drawer.appendChild(foot);

  var scrim = document.createElement("div");
  scrim.className = "md-scrim";
  scrim.setAttribute("data-open", "false");

  document.body.appendChild(scrim);
  document.body.appendChild(drawer);

  /* trigger: the new pages already have #mhBurger; the old pages get one built here */
  var trigger = document.getElementById("mhBurger");
  var bar = document.querySelector(".container.nav") || document.querySelector(".mh-bar");
  if (trigger) {
    trigger.setAttribute("aria-controls", "medadDrawer");
  } else {
    if (!bar) return;
    trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "md-burger";
    trigger.innerHTML = '<svg class="lu" aria-hidden="true"><use href="/assets/lucide-sprite.svg#menu"/></svg>';
    trigger.setAttribute("aria-label", "\u0641\u062a\u062d \u0627\u0644\u0642\u0627\u0626\u0645\u0629");
    trigger.setAttribute("aria-expanded", "false");
    trigger.setAttribute("aria-controls", "medadDrawer");
    bar.appendChild(trigger);
  }

  /* theme toggle in the mobile header, next to the burger (hidden on desktop) */
  var headTheme = document.createElement("button");
  headTheme.type = "button";
  headTheme.className = "md-themehead";
  headTheme.setAttribute("aria-label", "\u0627\u0644\u062a\u0628\u062f\u064a\u0644 \u0625\u0644\u0649 \u0627\u0644\u0648\u0636\u0639 \u0627\u0644\u0635\u0628\u0627\u062d\u064a");
  if (bar && trigger.parentNode === bar) {
    bar.insertBefore(headTheme, trigger);
  } else if (bar) {
    bar.appendChild(headTheme);
  }

  /* search icon in the mobile header (hidden on desktop, the top menu has its own links) */
  var headSearch = document.createElement("a");
  headSearch.className = "md-searchhead";
  headSearch.setAttribute("href", "/search/");
  headSearch.setAttribute("title", "\u0628\u062d\u062b \u0641\u064a \u0627\u0644\u0645\u0648\u0642\u0639");
  headSearch.setAttribute("aria-label", "\u0628\u062d\u062b \u0641\u064a \u0627\u0644\u0645\u0648\u0642\u0639");
  headSearch.innerHTML = '<svg class="lu" aria-hidden="true"><use href="/assets/lucide-sprite.svg#search"/></svg>';
  if (bar && headTheme.parentNode === bar) {
    bar.insertBefore(headSearch, headTheme);
  } else if (bar) {
    bar.appendChild(headSearch);
  }

  var closeBtn = head.querySelector(".md-close");
  var isOpen = false;

  function syncTheme() {
    var dark = document.documentElement.getAttribute("data-theme") !== "light";
    sw.setAttribute("data-on", dark ? "true" : "false");
    themeRow.setAttribute("aria-pressed", dark ? "true" : "false");
    headTheme.setAttribute("aria-label", dark ? "\u0627\u0644\u062a\u0628\u062f\u064a\u0644 \u0625\u0644\u0649 \u0627\u0644\u0648\u0636\u0639 \u0627\u0644\u0635\u0628\u0627\u062d\u064a" : "\u0627\u0644\u062a\u0628\u062f\u064a\u0644 \u0625\u0644\u0649 \u0627\u0644\u0648\u0636\u0639 \u0627\u0644\u0644\u064a\u0644\u064a");
    headTheme.innerHTML = '<svg class="lu" aria-hidden="true"><use href="/assets/lucide-sprite.svg#' + (dark ? "moon" : "sun") + '"/></svg>';
  }

  function toggleThemeNow() {
    if (typeof window.toggleTheme === "function") {
      window.toggleTheme();
    } else {
      var next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem("medad-theme", next); } catch (e) {}
    }
    var t = document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
    document.querySelectorAll('button[aria-label="theme"],button[aria-label="\u062a\u0628\u062f\u064a\u0644 \u0627\u0644\u0648\u0636\u0639 \u0627\u0644\u0644\u064a\u0644\u064a \u0648\u0627\u0644\u0635\u0628\u0627\u062d\u064a"]').forEach(function (b) {
      b.setAttribute("aria-pressed", t === "dark" ? "true" : "false");
    });
    syncTheme();
  }

  function setOpen(open) {
    isOpen = open;
    drawer.setAttribute("data-open", open ? "true" : "false");
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    try { drawer.inert = !open; } catch (e) {}
    scrim.setAttribute("data-open", open ? "true" : "false");
    trigger.setAttribute("aria-expanded", open ? "true" : "false");
    trigger.setAttribute("aria-label", open ? "\u0625\u063a\u0644\u0627\u0642 \u0627\u0644\u0642\u0627\u0626\u0645\u0629" : "\u0641\u062a\u062d \u0627\u0644\u0642\u0627\u0626\u0645\u0629");
    document.body.style.overflow = open ? "hidden" : "";
    document.body.classList.toggle("md-open", !!open);
    if (open) closeBtn.focus();
    else trigger.focus();
  }

  trigger.addEventListener("click", function () { setOpen(!isOpen); });
  closeBtn.addEventListener("click", function () { setOpen(false); });
  scrim.addEventListener("click", function () { setOpen(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && isOpen) setOpen(false);
  });
  drawer.addEventListener("click", function (e) {
    if (e.target.closest && e.target.closest("a.md-row")) setOpen(false);
  });

  themeRow.addEventListener("click", toggleThemeNow);
  headTheme.addEventListener("click", toggleThemeNow);

  syncTheme();
})();

/* --- Arabic eyebrows: dashboard content can still write English eyebrow labels,
   so translate the known ones at runtime. Brand names (MEDAD, MEDAD LEGAL) are left alone. --- */
(function(){
  var MAP={'FOUNDER':'المؤسس','FAQ':'أسئلة شائعة','MORE':'المزيد','SCOPE':'ما نعمل عليه',
    'WHAT TO BRING':'المستندات المطلوبة','WHAT AFFECTS IT':'ما يؤثر في المدة والتكلفة',
    'HOW WE WORK':'طريقة عملنا','WHERE IT GOES':'الجهة المختصة','ILLUSTRATIVE EXAMPLES':'أمثلة توضيحية',
    'FEES':'الأتعاب','SERVICES':'خدماتنا','HOW IT WORKS':'كيف تعمل','CONTACT':'تواصل',
    'CASE TYPES':'أنواع القضايا','TOOLS':'الأدوات','LEGAL INSIGHTS':'مقالات قانونية',
    'CONSULTATION':'استشارة','ABOUT':'عن مِداد','PRACTICE AREAS':'مجالات العمل','REVIEWS':'آراء العملاء',
    'YOUTUBE':'يوتيوب','KNOWLEDGE RESOURCES':'مصادر معرفية','CURRENT PROJECTS':'مشروعات حالية',
    'INTRODUCTION':'مقدمة','CYBERCRIME':'الجرائم الإلكترونية'};
  function fix(){
    var els=document.querySelectorAll('.eyebrow,.kick,.kicker');
    for(var i=0;i<els.length;i++){
      var e=els[i];
      if(e.closest('.brand')) continue;
      for(var j=0;j<e.childNodes.length;j++){
        var n=e.childNodes[j];
        if(n.nodeType!==3) continue;
        var t=n.nodeValue.trim(), up=t.toUpperCase();
        if(MAP[up]) n.nodeValue=n.nodeValue.replace(t,MAP[up]);
      }
    }
  }
  function start(){
    fix();
    try{ new MutationObserver(function(){ fix(); }).observe(document.body,{childList:true,subtree:true,characterData:true}); }catch(e){}
    setTimeout(fix,600); setTimeout(fix,1800); setTimeout(fix,4000);
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',start); else start();
})();
  /* top-nav active state (desktop): re-applied after the CMS rebuilds #navLinks */
function mdTopNavCurrent(){
  try{
    var here=location.pathname.replace(/index\.html$/,"");
    var list=document.querySelectorAll("header .nav-links a, header .mh-nav a");
    for(var k=0;k<list.length;k++){
      var a=list[k],u=null;
      try{u=new URL(a.getAttribute("href")||"",location.href).pathname.replace(/index\.html$/,"");}catch(e){continue;}
      var on=(u==="/")?(here==="/"):(here.indexOf(u)===0);
      if(on){if(a.getAttribute("aria-current")!=="page")a.setAttribute("aria-current","page");}
      else if(a.hasAttribute("aria-current")){a.removeAttribute("aria-current");}
    }
  }catch(e){}
}
function mdWatchNav(){
  mdTopNavCurrent();
  var nav=document.querySelector("header");
  if(!nav||!window.MutationObserver)return;
  var t=null;
  new MutationObserver(function(){
    if(t)clearTimeout(t);
    t=setTimeout(mdTopNavCurrent,60);
  }).observe(nav,{childList:true,subtree:true});
}
if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",mdWatchNav);}else{mdWatchNav();}
window.addEventListener("load",mdTopNavCurrent);

/* The drawer mirrors the header's full menu. The CMS injects the nine links into
   #navLinks after this script runs, so the drawer was built from the four static
   ones; rebuild the list in bar order once the nav is complete. */
(function(){
  var sync=function(){
    var nav=document.getElementById("navLinks");
    var list=document.querySelector(".md-drawer .md-list");
    if(!nav||!list)return;
    var items=[];
    Array.prototype.forEach.call(nav.querySelectorAll("a[href]"),function(a){
      items.push([a.getAttribute("href"),(a.textContent||"").trim()]);
    });
    if(items.length<7)return;
    var themeRow=list.querySelector(".md-theme");
    var here=location.pathname.replace(/index\.html$/,"");
    var rows=items.map(function(it){
      var a=document.createElement("a");
      a.className="md-row";a.href=it[0];a.textContent=it[1];
      var u=null;
      try{u=new URL(it[0],location.href).pathname.replace(/index\.html$/,"");}catch(e){}
      if(u!==null&&((u==="/")?here==="/":here.indexOf(u)===0))a.setAttribute("aria-current","page");
      return a;
    });
    Array.prototype.forEach.call(list.querySelectorAll("a.md-row"),function(a){
      if(a.parentNode)a.parentNode.removeChild(a);
    });
    rows.forEach(function(a){ if(themeRow)list.insertBefore(a,themeRow); else list.appendChild(a); });
  };
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",sync);
  setTimeout(sync,300);setTimeout(sync,1400);setTimeout(sync,3000);
  window.addEventListener("load",sync);
  var h=document.querySelector("header");
  if(h&&window.MutationObserver){new MutationObserver(sync).observe(h,{childList:true,subtree:true});}
})();
