#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني صفحات «مركز مِداد للبحث القانوني» وفهرس البحث من ملفات المشروع.

    python3 library/research/_build.py

بيقرا:
    library/research/sources.json      قاعدة المصادر (المصدر الوحيد للحقيقة)
    library/laws/_data.json            نصوص المواد المفهرسة

وبيكتب:
    library/research/index.json        فهرس البحث
    library/research/index.html        صفحة المركز والبحث
    library/research/sources/index.html  تصفح قاعدة المصادر
    library/research/review/index.html   مراجعة المصادر المكتشفة
    library/research/plan/index.html     خطة المشروع والمراحل

الهيدر والفوتر بيتاخدوا من library/index.html نفسه عشان الشكل يفضل واحد.
"""
import html, json, os, re
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = "https://medadlegal.github.io"
E = html.escape

CARD = ('<div class="lib-laws-card" style="border:1px solid var(--line,#E3D8C6);border-radius:14px;'
        'padding:16px 18px;margin:18px 0"><h2 style="font-size:1.05rem;margin:0 0 6px">'
        '<a href="/research/">مركز مِداد للبحث القانوني</a></h2><p style="margin:0">قاعدة مصادر قانونية '
        'مفحوصة (مصرية ودولية)، وبحث موحد في المصادر وفي نصوص المواد المفهرسة، مع حالة كل مصدر وتاريخ '
        'آخر فحص.</p><p style="margin:10px 0 0"><a class="btn btn-gold" href="/research/">افتح المركز</a></p></div>')


def patch_library_page():
    """يضيف كارت المركز لصفحة المكتبة. آمن لو القالب اتغير: بيدوّر على مرساة،
    ولو ملقاهاش بيحط الكارت قبل </main>. وبيتخطى لو الكارت موجود أصلًا."""
    path = os.path.join(ROOT, "library", "index.html")
    page = open(path, encoding="utf-8").read()
    if "/research/" in page:
        return "already"
    for anchor in ('<p style="margin:10px 0 0"><a class="btn btn-gold" href="/library/laws/">',
                   "تصفح مكتبة القوانين</a></p></div>", "</main>"):
        if anchor == "</main>":
            if anchor in page:
                page = page.replace(anchor, CARD + "\n" + anchor, 1)
                open(path, "w", encoding="utf-8").write(page)
                return "before-main"
            continue
        i = page.find(anchor)
        if i >= 0:
            end = page.find("</div>", i)
            if end > 0:
                page = page[:end + 6] + CARD + page[end + 6:]
                open(path, "w", encoding="utf-8").write(page)
                return "after-laws-card"
    raise SystemExit("مش لاقي مكان آمن لكارت المركز في library/index.html — البناء اتوقف")


SRC = json.load(open(os.path.join(HERE, "sources.json"), encoding="utf-8"))
LAWS = json.load(open(os.path.join(ROOT, "library", "laws", "_data.json"), encoding="utf-8"))
CHROME_SRC = open(os.path.join(ROOT, "library", "index.html"), encoding="utf-8").read()

CHROME = CHROME_SRC[CHROME_SRC.index("<body>"):CHROME_SRC.index("<main")]
TAIL = CHROME_SRC[CHROME_SRC.index("<footer"):]
# ضيف «مركز البحث» جوه القائمة الجانبية جنب المكتبة، من غير ما نلمس باقي الموقع
CHROME = CHROME.replace(
    '<a class="dr-link" href="/library/" aria-current="page">المكتبة</a>',
    '<a class="dr-link" href="/library/">المكتبة</a>\n'
    '  <a class="dr-link dr-sub" href="/research/">مركز البحث</a>')
TAIL = TAIL.replace('../assets/medad-cms.js', '/assets/medad-cms.js')
TAIL = TAIL.replace('<a href="/library/">المكتبة</a>',
                    '<a href="/library/">المكتبة</a><a href="/research/">مركز البحث</a>')

TRUST = {"official": "رسمي", "academic": "أكاديمي", "professional": "مهني",
         "unofficial": "غير رسمي", "commercial": "تجاري"}
TYPE = {"legislation": "تشريع", "gazette": "جريدة رسمية", "judiciary": "قضاء",
        "ministry": "جهة حكومية", "professional": "نقابة/مهني", "academic": "أكاديمي",
        "database": "قاعدة بيانات", "international": "دولي", "research": "بحث"}
COUNTRY = {"EG": "مصر", "SA": "السعودية", "AE": "الإمارات", "KW": "الكويت", "QA": "قطر",
           "BH": "البحرين", "OM": "عمان", "JO": "الأردن", "IQ": "العراق", "MA": "المغرب",
           "TN": "تونس", "DZ": "الجزائر", "LB": "لبنان", "INT": "دولي"}
SPEC_AR = {"general": "عام", "civil": "مدني", "procedure": "مرافعات", "evidence": "إثبات", "criminal": "جنائي",
           "criminal_procedure": "إجراءات جنائية", "commercial": "تجاري", "companies": "شركات", "investment": "استثمار",
           "admin": "إداري", "admin_judiciary": "قضاء إداري", "labour": "عمل", "social_insurance": "تأمينات",
           "family": "أحوال شخصية", "rent": "إيجارات", "realestate": "عقاري", "notary": "شهر عقاري", "tax": "ضرائب",
           "banking": "مصرفي", "ip": "ملكية فكرية", "arbitration": "تحكيم", "pil": "دولي خاص", "public_intl": "دولي عام",
           "consumer": "حماية مستهلك", "data": "حماية بيانات", "cyber": "جرائم إلكترونية", "competition": "منافسة",
           "insurance": "تأمين", "environment": "بيئة", "maritime": "بحري ونقل", "enforcement": "تنفيذ",
           "constitutional": "دستوري", "litigation": "تقاضي"}
STATUS_ORDER = ["ok", "blocked", "ratelimit", "notfound", "server_error", "tls", "timeout", "network", "unchecked"]
STATUS = {"ok": "متاح", "ratelimit": "حدّد الطلبات", "server_error": "خطأ من الخادم",
          "tls": "فشل شهادة TLS", "network": "تعذر الاتصال", "blocked": "يحجب الوصول الآلي", "timeout": "ما ردّش وقت الفحص",
          "unreachable": "تعذر الاتصال", "notfound": "الصفحة غير موجودة",
          "error": "خطأ من الخادم", "unchecked": "غير متحقق"}


def head(title, desc, path, extra_ld=None):
    url = SITE + path
    graph = [{"@type": "Organization", "@id": SITE + "/#organization", "name": "مِداد للمحاماة"},
             {"@type": "WebSite", "@id": SITE + "/#website", "name": "مِداد للمحاماة", "url": SITE + "/"}]
    if extra_ld:
        graph += extra_ld
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    return (
        '<!DOCTYPE html>\n<html lang="ar" dir="rtl"><head><script>try{var t=localStorage.getItem("medad-theme");'
        'document.documentElement.setAttribute("data-theme",t==="light"?"light":"dark");}catch(e){'
        'document.documentElement.setAttribute("data-theme","dark");}</script><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">\n'
        "<title>" + E(title) + '</title><meta name="description" content="' + E(desc) + '">\n'
        '<meta name="robots" content="index,follow"><meta name="theme-color" content="#321923">\n'
        '<link rel="canonical" href="' + url + '">\n'
        '<meta property="og:type" content="website"><meta property="og:title" content="' + E(title) + '">'
        '<meta property="og:description" content="' + E(desc) + '"><meta property="og:url" content="' + url + '">'
        '<meta property="og:site_name" content="مِداد للمحاماة"><meta property="og:locale" content="ar_EG">'
        '<meta property="og:image" content="' + SITE + '/og-image.jpg"><meta name="twitter:card" content="summary_large_image">\n'
        '<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/cairo-arabic.woff2" crossorigin>'
        '<link rel="stylesheet" href="/assets/site-fonts.33b655f5.css"><link rel="stylesheet" href="/assets/fonts/cairo.css">'
        '<link rel="stylesheet" href="/assets/medad-profile.css"><script src="/assets/medad-profile.js" defer></script>\n'
        '<link rel="stylesheet" href="/assets/medad-drawer.css?v=6"><link rel="stylesheet" href="/assets/medad-bar.css?v=15">\n'
        '<link rel="stylesheet" href="/research/assets/research.css?v=1">\n'
        '<script type="application/ld+json">' + ld + "</script>\n"
        '<link rel="icon" href="/assets/medad-mark.svg" type="image/svg+xml"></head>\n'
        '<body data-rs="' + (extra_ld and "" or "") + '">')


def page(title, desc, path, body, mode, ld=None):
    h = head(title, desc, path, ld).replace('<body data-rs="">', '<body data-rs="' + mode + '">')
    return (h + CHROME + '<main id="main-content" data-pagefind-body>' + body + "</main>\n" + TAIL +
            '\n<script src="/research/assets/research.js?v=1" defer></script>\n</body></html>\n')


def counts():
    src = SRC["sources"]
    st = {}
    for s in src:
        k = (s.get("check") or {}).get("status") or "unchecked"
        st[k] = st.get(k, 0) + 1
    return src, st


def build_index_json():
    src, st = counts()
    docs = []
    for s in src:
        if s.get("review") == "pending":
            continue
        docs.append({
            "kind": "source", "id": s["id"], "title": s["name"],
            "sub": "%s · %s · %s" % (TYPE.get(s["type"], s["type"]), COUNTRY.get(s["country"], s["country"]),
                                     TRUST.get(s["trust"], s["trust"])),
            "body": " ".join(filter(None, [s.get("name_en"), s.get("notes")])),
            "specs_ar": [SPEC_AR.get(x, x) for x in (s.get("specialties") or [])],
            "url": s.get("url"), "type": s["type"], "country": s["country"], "trust": s["trust"],
            "cost": s.get("cost"), "specs": s.get("specialties") or [],
            "search_mode": s.get("search_mode"), "check": s.get("check") or {},
            "search": s.get("search"),
        })
    law = LAWS["law"]
    for n, a in LAWS["articles"].items():
        text = " ".join(a.get("paras") or [])
        docs.append({
            "kind": "article", "id": "art-" + n,
            "title": "المادة %s — %s" % (n, law["title"]),
            "sub": "%s · %s" % (law["instrument"], law.get("chapter", "")),
            "body": text, "url": "/library/laws/cheque/#m" + n,
            "law": law["instrument"], "specs": ["commercial"], "country": "EG",
        })
    out = {"schema": "medad-research-index/1",
           "scope": {"sources": sum(1 for d in docs if d["kind"] == "source"),
                     "articles": len(LAWS["articles"]),
                     "pending": sum(1 for x in src if x.get("review") == "pending")},
           "docs": docs}
    p = os.path.join(HERE, "index.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return out


def build_search_page(ix):
    src_all, st = counts()
    src = [x for x in src_all if x.get("review") != "pending"]
    pending = len(src_all) - len(src)
    last = (SRC.get("updated") or "")[:10]
    def cnt(k):
        return sum(1 for x in src if ((x.get("check") or {}).get("status") or "unchecked") == k)
    unknown = sorted({((x.get("check") or {}).get("status") or "unchecked") for x in src} - set(STATUS_ORDER))
    assert not unknown, "حالات غير معروفة في sources.json: %s" % unknown
    parts = [("مصدر في القاعدة", len(src)),
             ("مصدر رسمي", sum(1 for x in src if x["trust"] == "official")),
             ("مادة قانونية مفهرسة", len(LAWS["articles"]))]
    parts += [(STATUS[k], cnt(k)) for k in STATUS_ORDER]
    stats_html = "".join('<div class="rs-stat"><b>%d</b><span>%s</span></div>' % (v, E(k)) for k, v in parts)
    # تحقق إن المجموع مطابق لعدد المصادر — الفحص ده بيمنع رقم مش متحقق من إنه يتنشر
    buckets = sum(cnt(k) for k in STATUS_ORDER)
    assert buckets == len(src), "مجموع الحالات (%d) مش مطابق لعدد المصادر (%d)" % (buckets, len(src))
    body = """
<section class="rs-hero"><div class="wrap">
  <h1>مركز مِداد للبحث القانوني</h1>
  <p class="lead">بوابة واحدة للمصادر القانونية المصرية والدولية، ونصوص المواد المفهرسة في مكتبة مِداد. كل نتيجة بتقولك نوعها ودرجة موثوقيتها وتاريخ آخر فحص لمصدرها.</p>
  <div class="rs-scope"><b>البحث بيدوّر في إيه بالظبط:</b> بيانات %d مصدر (اسم المصدر ووصفه وتخصصه — مش محتوى المواقع نفسها)، و<b>%d مادة قانونية</b> من مكتبة القوانين. <b>مش بيدوّر في</b> محتوى مواقع خارجية ولا في أحكام قضائية ولا في كتب، لأن المحتوى ده مش مفهرس عندنا. عشان تدوّر في صفحات الموقع، استخدم <a href="/search/">بحث الموقع</a>. ولو كتبت كلمة، بيظهرلك تحت كمان زرار بحث جاهز جوه <b>١٢ مصدر</b> عندهم صفحة بحث بتقبل الكلمة — بتفتح نتايجهم على موقعهم.</div>
  <form class="rs-search" id="rsForm" role="search" action="/research/" method="get">
    <input id="rsQuery" name="q" type="search" autocomplete="off" placeholder="مثال: محكمة النقض، تحكيم، المادة ٥٣٣، شيك" aria-label="كلمات البحث">
    <button class="rs-btn" type="submit">ابحث</button>
  </form>
  <div class="rs-modes" role="group" aria-label="طريقة البحث">
    <button class="rs-mode" type="button" data-mode="all" aria-pressed="true">كل الكلمات</button>
    <button class="rs-mode" type="button" data-mode="any" aria-pressed="false">أي كلمة</button>
    <button class="rs-mode" type="button" data-mode="phrase" aria-pressed="false">العبارة كما هي</button>
  </div>
  <div class="rs-filters">
    <div><label for="rsFkind">نوع النتيجة</label><select id="rsFkind"><option value="all">الكل</option><option value="source">مصادر</option><option value="article">مواد قانونية</option></select></div>
    <div><label for="rsFcountry">الدولة</label><select id="rsFcountry"></select></div>
    <div><label for="rsFtype">نوع المصدر</label><select id="rsFtype"></select></div>
    <div><label for="rsFspec">التخصص</label><select id="rsFspec"></select></div>
    <div><label for="rsFtrust">الموثوقية</label><select id="rsFtrust"></select></div>
    <div><label for="rsFstatus">حالة الفحص</label><select id="rsFstatus"></select></div>
    <div><label for="rsSort">الترتيب</label><select id="rsSort"><option value="relevance">الأكثر صلة</option><option value="recent">الأحدث فحصًا</option><option value="title">أبجدي</option></select></div>
  </div>
  <p class="rs-note">النتايج بتتعرض بحد أقصى <b>٦٠ نتيجة</b> مرتبة بالصلة. بتدوّر برقم مادة؟ اكتب «٥٣٣» أو «المادة 533». بتستبعد كلمة؟ حط قبلها علامة ناقص: <code>-قديم</code>. عايز عبارة كاملة؟ حطها بين علامتي تنصيص.</p>
</div></section>
<section class="section"><div class="wrap">
  <div class="rs-stats">%s</div>
  <p class="rs-note">آخر فحص للروابط: <b>%s</b>. المصادر اللي مش متفحصة مكتوب عليها «غير متحقق» — مش «شغال». وفيه <b>%d مصدر بانتظار المراجعة</b> مش داخلين في نتايج البحث لحد ما يتعتمدوا.</p>
  <div class="rs-sec"><h2>النتايج <span id="rsCount" class="rs-chip"></span></h2>
    <div class="rs-loading" id="rsLoading">بيحمّل فهرس المركز…</div>
    <div class="rs-error" id="rsError" hidden>تعذر تحميل فهرس المركز، فالبحث مش شغال دلوقتي. <button type="button" class="rs-btn rs-btn-ghost" style="padding:6px 14px;font-size:.8rem" id="rsRetry">حاول تاني</button><br><span style="font-size:.8rem">لو المشكلة استمرت، صفحة <a href="/library/laws/">مكتبة القوانين</a> و<a href="/research/sources/">قاعدة المصادر</a> لسه بيفتحوا.</span></div>
    <div class="rs-res" id="rsResults"></div></div>
</div></section>
<section class="section"><div class="wrap">
  <h2 style="font-size:1.15rem;margin:0 0 12px">تصفح المركز</h2>
  <div class="rs-cards">
    <a class="rs-card" href="/research/sources/"><h3>قاعدة المصادر</h3><p>%d مصدر بفلترة بالدولة والنوع والتخصص والموثوقية وحالة الفحص.</p></a>
    <a class="rs-card" href="/library/laws/"><h3>مكتبة القوانين</h3><p>نصوص المواد مادة مادة بمصدرها — أولها قانون الشيك، المواد ٤٧٢–٥٣٩.</p></a>
    <a class="rs-card" href="/research/review/"><h3>مراجعة المصادر</h3><p>المصادر المكتشفة حديثًا بانتظار اعتماد المسؤول قبل ما تدخل القاعدة.</p></a>
    <a class="rs-card" href="/research/plan/"><h3>خطة المشروع</h3><p>اللي اتنفذ، واللي جاي، واللي محتاج سيرفر أو اشتراك — بالصراحة.</p></a>
  </div>
  <div class="rs-warn"><b>حدود المركز دلوقتي:</b> مفيش بحث داخل نصوص الأحكام أو الكتب، لأن المحتوى ده مش متاح عندنا ولا مفهرس. مفيش مساعد ذكاء اصطناعي شغال — الواجهة والبنية موجودين، بس التشغيل محتاج مزود LLM مدفوع ووظيفة على سيرفر. راجع <a href="/research/plan/">الخطة</a>.</div>
</div></section>
""" % (len(src), len(LAWS["articles"]), stats_html, last or "—", pending, len(src))
    return page("مركز مِداد للبحث القانوني | مِداد للمحاماة",
                "مركز بحث قانوني: قاعدة مصادر مصرية ودولية مفحوصة، وبحث في نصوص المواد المفهرسة. كل نتيجة بنوعها ودرجة موثوقيتها وتاريخ فحصها.",
                "/research/", body, "search")


def build_sources_page():
    src, st = counts()
    body = """
<section class="rs-hero"><div class="wrap">
  <h1>قاعدة المصادر</h1>
  <p class="lead">%d مصدر معتمد: تشريعات وجرائد رسمية، جهات قضائية، قواعد بيانات، جامعات، ومنظمات دولية. الحالة والتاريخ جنب كل مصدر من فحص آلي حقيقي، مش تقدير. وفيه %d مصدر بانتظار المراجعة مش داخلين في الجدول.</p>
  <div class="rs-scope"><b>معنى الحالات:</b> «متاح» = الرابط رد بصفحة وقت الفحص. «يحجب الوصول الآلي» = الموقع رفض الطلب الآلي، والبديل زر «افتح المصدر وابحث يدويًا». «غير متحقق» = ما اتفحصش. فتح الصفحة مش دليل إن كل محتواها صحيح.</div>
</div></section>
<section class="section"><div class="wrap">
  <div class="rs-filters">
    <div><label for="rsBcountry">الدولة</label><select id="rsBcountry"></select></div>
    <div><label for="rsBtype">النوع</label><select id="rsBtype"></select></div>
    <div><label for="rsBspec">التخصص</label><select id="rsBspec"></select></div>
    <div><label for="rsBtrust">الموثوقية</label><select id="rsBtrust"></select></div>
    <div><label for="rsBstatus">حالة الفحص</label><select id="rsBstatus"></select></div>
  </div>
  <p class="rs-note"><b id="rsBCount"></b> — الترتيب زي ما هو في القاعدة.</p>
  <div class="rs-loading" id="rsLoading">بيحمّل قاعدة المصادر…</div>
  <div class="rs-error" id="rsError" hidden>تعذر تحميل قاعدة المصادر. <button type="button" class="rs-btn rs-btn-ghost" style="padding:6px 14px;font-size:.8rem" id="rsRetry">حاول تاني</button></div>
  <div class="rs-tbl-wrap"><table class="rs-tbl"><thead><tr><th>المصدر</th><th>الدولة</th><th>النوع</th><th>الموثوقية</th><th>التكلفة</th><th>حالة الفحص</th><th>آخر فحص</th></tr></thead><tbody id="rsBrowse"></tbody></table></div>
  <p class="rs-note">المصادر اللي بتحجب الفحص الآلي بتفضل في القاعدة — بس بتفتحها بإيدك. مفيش أي محاولة لتجاوز حماية أو تسجيل دخول.</p>
</div></section>
""" % (len([x for x in src if x.get("review") != "pending"]),
       len([x for x in src if x.get("review") == "pending"]))
    return page("قاعدة المصادر القانونية | مركز مِداد للبحث القانوني",
                "قاعدة مصادر مركز مِداد: مصادر مصرية وعربية ودولية بحالة فحص حقيقية وتاريخ آخر تحقق لكل مصدر.",
                "/research/sources/", body, "browse")


def build_review_page():
    body = """
<section class="rs-hero"><div class="wrap">
  <h1>مراجعة المصادر المكتشفة</h1>
  <p class="lead">المصادر الجديدة بتتحط هنا بحالة «بانتظار المراجعة» ومابتظهرش في نتايج البحث لحد ما المسؤول يعتمدها.</p>
  <div class="rs-warn"><b>بصراحة:</b> الصفحة دي شغالة بالملفات، مش بصلاحيات. زرار «اعتمد» بيطلع قرارك في صيغة JSON تنسخها في <code>library/research/sources.json</code> وتدفعها في commit. مفيش هنا تسجيل دخول ولا أدوار مستخدمين. المراجعة الحقيقية بصلاحيات (RLS + دور admin) محتاجة جدول في قاعدة البيانات ومفتاح إدارة — مش متاحين في المرحلة دي. يعني: أي حد يعرف الرابط يقدر يشوف الصفحة، فمفيش فيها أي بيانات خاصة.</div>
</div></section>
<section class="section"><div class="wrap">
  <h2 style="font-size:1.1rem;margin:0 0 10px">بانتظار المراجعة <span id="rsReviewCount" class="rs-chip"></span></h2>
  <div class="rs-loading" id="rsLoading">بيحمّل قائمة المراجعة…</div>
  <div class="rs-error" id="rsError" hidden>تعذر تحميل قائمة المراجعة. <button type="button" class="rs-btn rs-btn-ghost" style="padding:6px 14px;font-size:.8rem" id="rsRetry">حاول تاني</button></div>
  <div id="rsReview"></div>
  <div class="rs-sec"><h2>قرارك (JSON)</h2>
    <p class="rs-note">انسخ ده والصقه في أداة المراجعة عندك، أو ابعتني بيه وأنا أطبّقه في الملف:</p>
    <textarea id="rsPatch" rows="6" style="width:100%;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px;color:var(--ink);font-family:monospace;font-size:.85rem" placeholder="اختار «اعتمد» أو «ارفض» على مصدر فوق، والقرار هيظهر هنا"></textarea>
  </div>
</div></section>
"""
    return page("مراجعة المصادر | مركز مِداد للبحث القانوني",
                "مراجعة المصادر المكتشفة حديثًا في مركز مِداد قبل اعتمادها في قاعدة المصادر.",
                "/research/review/", body, "review")


def _tbl(rows, head=("البند", "ينفع ستاتيك؟", "محتاج backend/DB؟", "محتاج AI مدفوع؟", "البيانات متاحة؟", "الحكم")):
    def cell(x):
        x = E(x)
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", x)
    out = ['<div class="rs-tbl-wrap"><table class="rs-tbl"><thead><tr>']
    out += ["<th>" + E(h) + "</th>" for h in head]
    out.append("</tr></thead><tbody>")
    for r in rows:
        out.append("<tr>" + "".join("<td>" + cell(c) + "</td>" for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def build_plan_page():
    import _plan_data as P
    body = """
<section class="rs-hero"><div class="wrap">
  <h1>خطة مركز مِداد للبحث القانوني</h1>
  <p class="lead">إيه اللي اتنفذ فعلًا، وإيه اللي جاي، وإيه اللي محتاج سيرفر أو فلوس أو بيانات مش موجودة. كل بند مكتوب قدامه الحقيقة، مش وعد.</p>
  <div class="rs-scope"><b>القاعدة اللي ماشيين عليها:</b> مفيش وظيفة تتكتب «شغالة» قبل ما تتجرب. ومفيش خلط بين عدد روابط المواقع وعدد الأحكام أو التشريعات المفهرسة فعلًا. الرقم اللي في الصفحة الرئيسية بيقول «مصدر» و«مادة» — مش «حكم».</div>
</div></section>
<section class="section"><div class="wrap">
  <div class="rs-sec"><h2>المرحلة ١ — اللي اتنفذ واتجرّب</h2>""" + _tbl(P.PHASE1) + """</div>
  <div class="rs-sec"><h2>المراحل ٢–٥ من البرومبت الأساسي</h2>""" + _tbl(P.PHASES) + """</div>
  <div class="rs-sec"><h2>المرحلة المتقدمة — الجزء ٢ (محرك البحث والسوابق والمراقبة)</h2>""" + _tbl(P.ADV2) + """</div>
  <div class="rs-sec"><h2>المرحلة المتقدمة — الجزء ٣ (الذكاء القانوني)</h2>
    <p class="rs-note">معظم الجزء ده مستحيل على استضافة ثابتة: محتاج قاعدة بيانات وتخزين ملفات وOCR وموديل لغوي. البنود اللي تحت كلها مؤجلة إلا اللي مكتوب قدامها غير كده.</p>""" + _tbl(P.ADV3) + """</div>
  <div class="rs-sec"><h2>المرحلة المتقدمة — الجزء ٤ (نظام تشغيل المكتب)</h2>
    <p class="rs-note">قيدين لازم يتقالوا صريح: <b>n8n وOllama محتاجين جهاز شغّال ٢٤ ساعة في المكتب</b> — مش متاح لنا. والوكلاء اللي بنشتغل بيها وكلاء مهام مؤقتة، مش وكلاء دائمين بموديلات مستقلة وصلاحيات مخزّنة.</p>""" + _tbl(P.ADV4) + """</div>
</div></section>
<section class="section"><div class="wrap">
  <h2 style="font-size:1.15rem;margin:0 0 12px">ملخص القرار: إيه اللي ينفع دلوقتي</h2>
  <div class="rs-cards">""" + "".join(
      '<div class="rs-card"><h3>' + E(t) + "</h3><ul style=\"margin:8px 0 0;padding-inline-start:18px;font-size:.86rem;line-height:1.9;color:var(--ink-soft)\">" +
      "".join("<li>" + E(i) + "</li>" for i in items) + "</ul></div>"
      for t, items in P.SUMMARY) + """</div>
  <div class="rs-warn"><b>الخلاصة:</b> المرحلة ١ اتبنت على الموجود ببلاش. اللي بعدها إما شغل على نفس الأساس (مجاني)، أو محتاج جهاز المكتب، أو محتاج فلوس، أو مستني بيانات مش متاحة أصلًا. اختيار الوحدة الجاية قرار المستشار، وأنا بنفذ اللي يختاره.</div>
</div></section>
"""
    return page("خطة مركز البحث — إيه اللي اتنفذ وإيه اللي محتاج فلوس | مِداد للمحاماة",
                "خطة مركز مِداد للبحث القانوني: ما تم تنفيذه، وما يحتاج سيرفر أو ذكاء اصطناعي مدفوع أو بيانات غير متاحة.",
                "/research/plan/", body, "plan")


def validate_outputs(files):
    """نتحقق من الناتج قبل ما يلمس أي ملف شغال."""
    for rel, content in files.items():
        assert len(content) > 2000, "الملف %s فاضي أو ناقص (%d بايت)" % (rel, len(content))
        if not rel.endswith(".json"):
            assert "<main" in content and "</html>" in content, "الصفحة %s مش مكتملة" % rel
            if "plan/" not in rel:
                assert "rs-loading" in content, "الصفحة %s مفيهاش حالة تحميل" % rel
            assert "/research/assets/research.js" in content, "الصفحة %s مش مربوطة بالبحث" % rel
    ix = files["index.json"]
    assert '"docs"' in ix and len(ix) > 10000, "الفهرس ناقص"
    assert "built" not in ix, "الفهرس فيه توقيت بيتغير كل بناء"


def main():
    ix = build_index_json()
    files = {
        "index.json": json.dumps(ix, ensure_ascii=False, separators=(",", ":")),
        "index.html": build_search_page(ix),
        "sources/index.html": build_sources_page(),
        "review/index.html": build_review_page(),
        "plan/index.html": build_plan_page(),
    }
    validate_outputs(files)
    tmpdir = os.path.join(HERE, ".build-tmp")
    for rel in files:                      # سطر جديد في الآخر: نفس اللي بيحصل عند الحفظ من محرر GitHub
        if not files[rel].endswith("\n"):
            files[rel] += "\n"
    for rel, content in files.items():
        dst = os.path.join(tmpdir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "w", encoding="utf-8").write(content)
    for rel in files:                       # الاستبدال بعد نجاح التحقق بس
        dst = os.path.join(HERE, rel)
        os.makedirs(os.path.dirname(dst) or HERE, exist_ok=True)
        os.replace(os.path.join(tmpdir, rel), dst)
    import shutil; shutil.rmtree(tmpdir, ignore_errors=True)
    print("library page:", patch_library_page())
    print("docs:", len(ix["docs"]), "| sources:", ix["scope"]["sources"],
          "| articles:", ix["scope"]["articles"], "| pending:", ix["scope"]["pending"])


if __name__ == "__main__":
    main()
