#!/usr/bin/env python3
"""Regenerate the article pages from the articles table in Supabase.

Reads published rows with the public anon key, renders each one through
_cms/article.html, and rewrites articles/<slug>/index.html only when the
result differs from what is on disk.

Rules this script keeps:
  * a slug with no existing page is never created - it is logged and skipped
  * a published row that has a page but no card on /articles/ gets a card at the
    top of the list; existing cards are never reordered or rewritten
  * a row with an empty body is never written - it is logged and skipped
  * nothing is deleted, and no URL moves
  * any network or template error exits non-zero, so a workflow run fails loudly

Usage:
  python3 _cms/build_articles.py --check    # render and report, write nothing
  python3 _cms/build_articles.py            # write pages that actually changed
"""
import json, os, re, sys, urllib.request, urllib.error
from urllib.parse import quote

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://xwkyiuuxccdrnipveoto.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_ANON_KEY", "sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR")
SITE = "https://medadlegal.github.io"
SITE_NAME = "مِداد للمحاماة"
AUTHOR = "محمود هشام محمود أبو الفضل"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seo_post import digits, add_breadcrumb
import jsonld

TPL_PATH = os.path.join(ROOT, "_cms", "article.html")
FROZEN_PATH = os.path.join(ROOT, "_cms", "frozen.txt")


def frozen_slugs():
    """Pages that must never be regenerated, one slug per line, '#' comments.

    Used for a page whose live file cannot be reproduced from the database yet.
    It is skipped and logged on every run instead of being rewritten.
    """
    if not os.path.exists(FROZEN_PATH):
        return {}
    out = {}
    for line in open(FROZEN_PATH, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        slug, _, why = line.partition(":")
        out[slug.strip()] = why.strip() or "frozen"
    return out


def plain(h):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h or "")).strip()


AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def read_minutes(raw):
    """رقم الدقايق بس، بأرقام لاتينية. أي صيغة تانية (زي «8 دقايق قراية») بتتحول لرقم."""
    s = str(raw or "").translate(AR_DIGITS)
    m = re.search(r"\d+", s)
    return m.group(0) if m else ""


def read_label(raw):
    n = read_minutes(raw)
    return ("قراءة " + n + " دقائق · مِداد للمحاماة") if n else "مِداد للمحاماة"


def clean_sources(html):
    """يشيل أي <li> فاضي أو فيه شرطات بس — بيانات القاعدة ساعات بتحط «--» كعنصر مؤقت."""
    def repl(m):
        inner = plain(m.group(2))
        if not inner or re.fullmatch(r"[-\u2013\u2014\u2212\s]+", inner):
            return ""
        return m.group(0)
    return re.sub(r"(<li[^>]*>)(.*?)(</li>)", repl, html or "", flags=re.S)


def strip_dup_toc(body):
    """«في السطور دي» بتتكتب في القالب كعنوان الفهرس، وساعات بتيجي كمان أول سطر في نص المقال."""
    return re.sub(r"^\s*<h2[^>]*>\s*في السطور دي\s*</h2>\s*", "", body or "", count=1)


def fetch_rows():
    url = (SUPABASE_URL + "/rest/v1/articles?select=*&published=eq.true"
           "&order=published_at.asc.nullslast,created_at.asc")
    req = urllib.request.Request(url, headers={
        "apikey": SUPABASE_KEY, "Authorization": "Bearer " + SUPABASE_KEY,
        "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.loads(r.read().decode("utf-8"))
    if not isinstance(rows, list):
        raise SystemExit("supabase returned %r, expected a list of rows" % type(rows))
    return rows


AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def cairo_date(value):
    """ISO timestamp -> 'D <arabic month> YYYY' in Cairo time, or ''."""
    if not value:
        return ""
    try:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        v = str(value).replace("Z", "+00:00")
        if re.search(r"[+-]\d\d$", v):
            v += ":00"
        dt = datetime.fromisoformat(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo("UTC"))
        dt = dt.astimezone(ZoneInfo("Africa/Cairo"))
    except Exception:
        return ""
    return "%d %s %d" % (dt.day, AR_MONTHS[dt.month - 1], dt.year)


def latest_update(rows):
    """Newest real edit across the published rows, as a Cairo date string."""
    best, best_dt = "", None
    for row in rows:
        raw = row.get("updated_at") or row.get("published_at") or row.get("created_at")
        if not raw:
            continue
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except Exception:
            continue
        if best_dt is None or dt > best_dt:
            best_dt, best = dt, raw
    return cairo_date(best)



CATEGORY_BY_SLUG = {
    "kafala-qard-egypt": "commercial",
    "mirath-egypt": "family",
    "alimony-amount-egypt-guide": "family",
    "custody-egypt": "family",
    "khul-egypt": "family",
    "muta-amount-egypt": "family",
    "arrest-rights-egypt": "crime",
    "crime-types-egypt": "crime",
    "sab-qazf-facebook-egypt": "crime",
    "trust-receipt-egypt": "crime",
    "fasl-taasofi": "labour",
    "old-rent-law-164-2025-egypt": "rent",
    "tenant-eviction-egypt": "rent",
    "cyber-extortion-egypt": "cyber",
    "whatsapp-evidence-egypt": "cyber",
    "bounced-cheque-egypt": "commercial",
    "deadlines": "procedure",
    "blank-signature-egypt": "procedure",
    "wakala-aam-khas": "procedure",
    "end-of-service-award-egypt": "labour"
}


def card_html(row):
    """One /articles/ card for a published row, or '' when it has no page yet."""
    slug = row.get("slug") or ""
    title = row.get("title_ar") or ""
    if not slug or not title:
        return ""
    if not os.path.exists(os.path.join(ROOT, "articles", slug, "index.html")):
        return ""
    img_path = row_image(row)
    img = ""
    if img_path:
        name = os.path.basename(img_path)
        stem, ext = os.path.splitext(name)
        base = os.path.dirname(img_path)          # ../../assets/img/thumbs
        rel = base.replace("../../", "../", 1)    # cards live one level up
        src = rel + "/" + name
        srcset = ""
        w480 = os.path.join(ROOT, "assets/img/thumbs", stem + "-480.webp")
        w960 = os.path.join(ROOT, "assets/img/thumbs", stem + "-960.webp")
        if os.path.exists(w480) and os.path.exists(w960):
            srcset = (' srcset="%s/%s-480.webp 480w, %s/%s-960.webp 960w"'
                      ' sizes="(min-width:960px) 380px, (min-width:600px) 46vw, 92vw"'
                      % (rel, stem, rel, stem))
        img = ('<img%s src="%s" alt="%s" width="1200" height="675" loading="lazy" decoding="async">'
               % (srcset, src, title))
    excerpt = row.get("excerpt_ar") or ""
    cat = CATEGORY_BY_SLUG.get(slug, "")
    cat_attr = (' data-cat="%s"' % cat) if cat else ""
    return ('<a class="acard"%s href="%s/articles/%s/">%s<div class="acard-b"><h2>%s</h2>'
            '<p>%s</p><span class="acard-l">اقرأ المقال ←</span></div></a>'
            % (cat_attr, SITE, slug, img, title, excerpt))


def _card_exists(html, slug):
    """هل بطاقة المقال دي موجودة خلاص في /articles/؟

    لازم ندوّر على الـhref لوحده، مش على class="acard" ملزوق فيه: الكارت فيه
    data-cat بينهم، فالفحص القديم ما كانش بيلاقي حاجة وكل تشغيل كان بيضيف نسخة
    جديدة من كل كارت (وصل 704 كارت لـ16 مقال)."""
    pat = r'class="acard"[^>]*href="%s/articles/%s/"' % (re.escape(SITE), re.escape(slug))
    return re.search(pat, html) is not None

def stamp_cards(rows, check):
    """Add a card to /articles/ for any published row that has a page but no card.

    Cards that are already there are never reordered or rewritten, so a hand
    edit survives. A new row lands at the top of the list (newest first).
    """
    path = os.path.join(ROOT, "articles", "index.html")
    if not os.path.exists(path):
        return []
    html = open(path, encoding="utf-8").read()
    original = html
    added = []
    anchor = '<a class="acard"'
    for row in rows:
        slug = row.get("slug") or ""
        if not slug:
            continue
        if _card_exists(html, slug):
            continue
        card = card_html(row)
        if not card:
            continue
        at = html.find(anchor)
        if at < 0:
            break
        html = html[:at] + card + html[at:]
        added.append(slug)
    if html == original:
        return []
    if not check:
        open(path, "w", encoding="utf-8").write(html)
    return added

def stamp_index(rows, check):
    """Keep the 'آخر تحديث' line on /articles/ equal to the newest article edit."""
    path = os.path.join(ROOT, "articles", "index.html")
    stamp = latest_update(rows)
    if not stamp or not os.path.exists(path):
        return None
    html = open(path, encoding="utf-8").read()
    new = re.sub(r"(آخر تحديث:\s*)[^<]+", lambda m: m.group(1) + stamp, html, count=1)
    if new == html:
        return None
    if not check:
        open(path, "w", encoding="utf-8").write(new)
    return "articles/index.html (%s)" % stamp


def iso_date(value):
    """ISO timestamp -> YYYY-MM-DD in Cairo time (sitemap lastmod)."""
    if not value:
        return ""
    try:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        v = str(value).replace("Z", "+00:00")
        if re.search(r"[+-]\d\d$", v):
            v += ":00"
        dt = datetime.fromisoformat(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo("UTC"))
        return dt.astimezone(ZoneInfo("Africa/Cairo")).date().isoformat()
    except Exception:
        m = re.match(r"^(\d{4}-\d{2}-\d{2})", str(value))
        return m.group(1) if m else ""



AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

def _ar_date(iso):
    """2026-12-28 -> 28 ديسمبر 2026 (أرقام لاتينية زي باقي الموقع)."""
    try:
        y, m, d = (iso or "")[:10].split("-")
        return "%d %s %s" % (int(d), AR_MONTHS[int(m) - 1], y)
    except Exception:
        return ""

def _card_meta(slug):
    """تاريخ النشر ووقت القراءة من صفحة المقال نفسها."""
    p = os.path.join(ROOT, "articles", slug, "index.html")
    if not os.path.exists(p):
        return "", ""
    h = open(p, encoding="utf-8").read()
    m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', h)
    date = _ar_date(m.group(1)) if m else ""
    r = re.search(r"قراءة\s*([0-9]+)\s*دقائق", h)
    minutes = r.group(1) if r else ""
    return date, minutes

def home_cards_html(rows=None):
    """كروت «أحدث المقالات» في الرئيسية من أول تلات كروت في /articles/.

    مصدرها فهرس المقالات نفسه مش جدول القاعدة: المقالات اللي بتتنشر من ملف
    (زي مقال اليوم) مش بتبقى في الجدول، وكانت الرئيسية هتفضل تعرض القديم.
    ترتيب الفهرس هو الأحدث أولًا، فالتلاتة الأوائل هما الأحدث فعلًا."""
    idx_path = os.path.join(ROOT, "articles", "index.html")
    if not os.path.exists(idx_path):
        return ""
    idx = open(idx_path, encoding="utf-8").read()
    out = []
    for m in re.finditer(r'<a class="acard"[^>]*href="[^"]*/articles/([a-z0-9-]+)/"[^>]*>(.*?)</a>', idx, re.S):
        slug, inner = m.group(1), m.group(2)
        t = re.search(r"<h2>(.*?)</h2>", inner, re.S)
        p = re.search(r"<p>(.*?)</p>", inner, re.S)
        if not t:
            continue
        title = re.sub(r"<[^>]+>", "", t.group(1)).strip()
        excerpt = re.sub(r"<[^>]+>", "", p.group(1)).strip() if p else ""
        if len(excerpt) > 165:
            excerpt = excerpt[:165].rsplit(" ", 1)[0] + "…"
        date, minutes = _card_meta(slug)
        meta = " · ".join(x for x in (date, (minutes + " دقائق قراءة") if minutes else "") if x)
        out.append('<a class="card article-card" href="./articles/%s/"> <span class="cat">القانون</span>'
                   '<h3>%s</h3> <p>%s</p> <span class="meta">%s</span></a>'
                   % (slug, title, excerpt, meta))
        if len(out) == 3:
            break
    if len(out) < 3:
        return ""
    return '<div class="grid grid-3">' + "".join(out) + "</div>"

def stamp_home_articles(rows, check):
    """يستبدل كروت الرئيسية بالثلاثة الجدد الحقيقيين. بيرجع True لو اتغيّرت."""
    path = os.path.join(ROOT, "index.html")
    if not os.path.exists(path):
        return False
    html = open(path, encoding="utf-8").read()
    at = html.find('data-section="articles"')
    if at < 0:
        return False
    end = html.find("</section>", at)
    seg = html[at:end]
    m = re.search(r'<div class="grid grid-3">.*?</div>', seg, re.S)
    if not m:
        return False
    block = home_cards_html(rows)
    if m.group(0) == block:
        return False
    seg2 = seg[:m.start()] + block + seg[m.end():]
    out = html[:at] + seg2 + html[end:]
    if not check:
        open(path, "w", encoding="utf-8").write(out)
    return True


def stamp_sitemap(rows, check):
    """Keep sitemap.xml article entries and their lastmod in step with the DB."""
    path = os.path.join(ROOT, "sitemap.xml")
    if not os.path.exists(path):
        return []
    xml = open(path, encoding="utf-8").read()
    original = xml
    changed = []
    newest = ""
    for row in rows:
        slug = row.get("slug") or ""
        if not slug:
            continue
        day = iso_date(row.get("updated_at") or row.get("published_at") or row.get("created_at"))
        if not day:
            continue
        newest = max(newest, day)
        loc = SITE + "/articles/" + slug + "/"
        pat = re.compile(r"(<loc>" + re.escape(loc) + r"</loc>)(.*?)(</url>)", re.S)
        m = pat.search(xml)
        if m:
            block = m.group(2)
            new_block = re.sub(r"<lastmod>[^<]*</lastmod>", "<lastmod>" + day + "</lastmod>", block, count=1)
            if "<lastmod>" not in block:
                new_block = block + "<lastmod>" + day + "</lastmod>"
            if new_block != block:
                xml = xml[:m.start(2)] + new_block + xml[m.end(2):]
                changed.append(slug)
        else:
            entry = ('  <url><loc>' + loc + '</loc><lastmod>' + day +
                     '</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>\n')
            xml = xml.replace("</urlset>", entry + "</urlset>")
            changed.append(slug + " (added)")
    if newest:
        pat = re.compile(r"(<loc>" + re.escape(SITE + "/articles/") + r"</loc>)(.*?)(</url>)", re.S)
        m = pat.search(xml)
        if m:
            block = m.group(2)
            new_block = re.sub(r"<lastmod>[^<]*</lastmod>", "<lastmod>" + newest + "</lastmod>", block, count=1)
            if new_block != block:
                xml = xml[:m.start(2)] + new_block + xml[m.end(2):]
                changed.append("articles index")
    if xml == original:
        return []
    if not check:
        open(path, "w", encoding="utf-8").write(xml)
    return changed


def og_image(row, slug):
    """Social card image: an uploaded absolute URL, else the local thumb."""
    p = (row.get("image_path") or "").strip()
    if p.startswith("http://") or p.startswith("https://"):
        return p
    return SITE + "/assets/img/thumbs/" + slug + ".jpg"



BRAND_SUFFIX = " — محمود هشام محامي | مِداد للمحاماة"

def brand_title(title):
    """صيغة التايتل المعتمدة: «<الموضوع> — محمود هشام محامي | مِداد للمحاماة»."""
    t = (title or "").strip()
    # شيل أي لاحقة علامة موجودة بالكامل قبل ما نضيفها، عشان ما تتكررش
    t = re.sub(r"\s*—\s*محمود هشام محامي\s*\|\s*مِداد للمحاماة\s*$", "", t)
    t = re.sub(r"\s*\|\s*مِداد للمحاماة\s*$", "", t)
    t = re.sub(r"\s*—\s*محمود هشام محامي\s*$", "", t)
    return t + BRAND_SUFFIX

def row_image(row):
    """صورة المقال: اللي متسجلة في الصف، ولو الصف مفيهوش صورة والمصغّر بتاع
    نفس الـslug موجود في assets/img/thumbs، بنستخدمه بدل ما الصفحة تطلع من غير هيرو.
    الصفوف اللي فيها صورة ما بتتأثرش خالص."""
    img = (row.get("image_path") or "").strip()
    if img:
        return img
    slug = row.get("slug") or ""
    if slug and os.path.exists(os.path.join(ROOT, "assets/img/thumbs", slug + ".jpg")):
        return "../../assets/img/thumbs/%s.jpg" % slug
    return ""

def record(row):
    slug = row["slug"]
    src = row.get("sources_ar")
    if not isinstance(src, dict):
        src = {}
    h1 = row.get("title_ar") or ""
    dpub = (row.get("published_at") or row.get("created_at") or "")[:10]
    dmod = (row.get("updated_at") or "")[:10] or dpub
    related = []
    for x in (row.get("related") or []):
        if isinstance(x, dict) and x.get("href"):
            related.append((x["href"], x.get("title") or ""))
    toc = [t for t in (row.get("toc_ar") or []) if isinstance(t, str)]
    body = row.get("body_ar") or ""
    faq = []
    for x in (row.get("faq_ar") or []):
        if isinstance(x, dict) and x.get("q"):
            faq.append({"q": x["q"], "a": x.get("a") or ""})
    if not faq:
        for m in re.finditer(r'<p class="qa">\s*<strong>(.*?)</strong>(.*?)</p>', body, re.S):
            faq.append({"q": plain(m.group(1)), "a": plain(m.group(2))})
    return {
        "slug": slug,
        "video_id": row.get("video_id") or "",
        "h1": h1,
        # a row published from the phone may carry no SEO fields: fall back to the
        # headline and the excerpt so <title>, og: and the meta description are
        # never empty on the live page
        "seo_title": brand_title(row.get("seo_title_ar") or plain(h1)),
        "seo_desc": (row.get("seo_desc_ar") or plain(row.get("excerpt_ar") or "")
                     or plain(body)[:155]),
        "canonical": SITE + "/articles/" + slug + "/",
        "og_image": og_image(row, slug),
        "hero_src": row_image(row),
        "hero_alt": plain(h1),
        "kicker": row.get("kicker_ar") or "",
        "read_minutes": read_minutes(row.get("read_minutes_ar")),
        "toc": toc,
        "body_html": strip_dup_toc(row.get("body_ar") or ""),
        "note_html": src.get("note") or "",
        "sources_html": clean_sources(src.get("html") or ""),
        "related": related,
        "nums": src.get("nums") or "",
        "share_title": row.get("share_title_ar") or plain(h1),
        "date_published": dpub,
        "date_modified": dmod,
        "faq": faq,
    }


def jsonld_article(r):
    o = {"@context": "https://schema.org", "@type": "Article", "headline": r["h1"],
         "description": r["seo_desc"], "url": r["canonical"], "mainEntityOfPage": r["canonical"],
         "inLanguage": "ar", "datePublished": r["date_published"], "dateModified": r["date_modified"],
         "author": {"@type": "Person", "name": AUTHOR, "url": SITE + "/founder/",
                    "@id": SITE + "/founder/#founder"},
         "publisher": {"@type": "Organization", "name": SITE_NAME, "url": SITE + "/"}}
    if r["hero_src"]:
        hero = r["hero_src"]
        o["image"] = hero if hero.startswith("http") else SITE + "/" + re.sub(r"^(\.\./)+", "", hero)
    return ('<script type="application/ld+json">' +
            json.dumps(o, ensure_ascii=False, separators=(",", ":")) + "</script>")


def jsonld_faq(r):
    if not r["faq"]:
        return ""
    o = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["q"],
         "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in r["faq"]]}
    return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + "</script>"


def cta(r):
    pre = ('<div class="aconsult"><div class="cta-box"><h3>محتاج مساعدة قانونية؟</h3>\n'
           '<p>مكتب مِداد للمحاماة (بإدارة الأستاذ محمود هشام). اطلب استشارة من الموقع أو كلمنا على واتساب: 01035718878.</p>')
    note = r["note_html"]
    has_src = bool(r["sources_html"])
    if note and not has_src:
        s = pre + '\n\n<p class="n">' + note + '</p>'
    else:
        s = pre + '\n'
    s += ('<div class="btns"><a class="btn btn-g" href="/book/">احجز استشارة</a>'
          '</div></div></div>')
    if has_src:
        s += ('\n<div class="asrc"><h2>المصادر</h2><ul class="bullets">\n' + r["sources_html"] +
              "\n</ul>")
        if note:
            s += "\n<p><em>" + note + "</em></p>"
        return s + "</div>\n"
    return s + "\n\n"


def _norm(t):
    return re.sub(r"[^0-9A-Za-z\u0600-\u06FF]+", "", t or "")


def faq_block(r):
    faq = r.get("faq") or []
    if not faq:
        return ""
    body = _norm(plain(r["body_html"]))
    missing = [f for f in faq if _norm(plain(f.get("q"))) not in body]
    if not missing:
        return ""
    out = "<h2>أسئلة شائعة</h2>"
    for f in missing:
        out += '\n<p class="qa"><strong>' + f["q"] + "</strong> " + f.get("a", "") + "</p>"
    return out



YT_IFRAME_RE = re.compile(
    r'<div style="position:relative;padding-top:56\.25%;margin:20px 0">'
    r'<iframe src="https://www\.youtube-nocookie\.com/embed/([A-Za-z0-9_-]{11})"([^>]*)></iframe></div>')

def lite_youtube(html):
    """استبدال إطار يوتيوب المباشر ببلوك lite-youtube-embed (صورة غلاف + تشغيل عند الضغط)."""
    def rep(m):
        vid, attrs = m.group(1), m.group(2)
        tm = re.search(r'title="([^"]*)"', attrs)
        title = tm.group(1) if tm else ""
        return ('<lite-youtube videoid="%s" title="%s" playlabel="تشغيل الفيديو" '
                'params="rel=0&playsinline=1" style="margin:20px 0;max-width:100%%"></lite-youtube>' % (vid, title))
    return YT_IFRAME_RE.sub(rep, html)


HERO_IMG_RE = re.compile(r'<img id="heroimg" src="([^"]+\.jpg)"([^>]*)>')

def _asset_exists(rel):
    """هل الملف ده موجود فعلًا في الريبو؟ المسار جاي نسبي من صفحة المقال."""
    p = rel.split('?')[0]
    while p.startswith('../'):
        p = p[3:]
    p = p.lstrip('/')
    return os.path.exists(os.path.join(ROOT, p))

def hero_picture(html):
    """غلاف المقال: AVIF ثم WebP ثم JPG، مع preload لأخف صيغة موجودة فعلًا.
    بنحط بس الصيغ اللي ملفها على القرص، عشان الصفحة ما تطلبش صورة 404."""
    m = HERO_IMG_RE.search(html)
    if not m:
        return html
    src, rest = m.group(1), m.group(2)
    avif, webp = src[:-4] + ".avif", src[:-4] + ".webp"
    have_avif, have_webp = _asset_exists(avif), _asset_exists(webp)
    sources = ""
    if have_avif:
        sources += '<source type="image/avif" srcset="%s">' % avif
    if have_webp:
        sources += '<source type="image/webp" srcset="%s">' % webp
    if sources:
        pic = '<picture>' + sources + '<img id="heroimg" src="%s"%s></picture>' % (src, rest)
        html = html[:m.start()] + pic + html[m.end():]
    if have_avif:
        preload, ptype = avif, "image/avif"
    elif have_webp:
        preload, ptype = webp, "image/webp"
    else:
        preload, ptype = None, None
    if preload and 'rel="preload" as="image"' not in html:
        html = html.replace('</head>', '<link rel="preload" as="image" href="%s" type="%s" fetchpriority="high"></head>' % (preload, ptype), 1)
    return html

def render(r, tpl):
    vals = {
        "SEO_TITLE": r["seo_title"], "SEO_DESC": r["seo_desc"], "CANONICAL": r["canonical"],
        "OG_IMAGE": r["og_image"], "JSONLD_ARTICLE": jsonld_article(r), "JSONLD_FAQ": jsonld_faq(r),
        "HERO_IMG": ('<img id="heroimg" src="' + r["hero_src"] + '" alt="' + r["hero_alt"] +
                     '" width="1280" height="720" style="width:100%;height:auto;border-radius:14px;'
                     'margin:0 0 22px;display:block" fetchpriority="high" decoding="async">'
                     if r["hero_src"] else ""),
        "KICKER": r["kicker"], "H1": r["h1"], "READ_MINUTES": r["read_minutes"],
        "UPDATED_ISO": r.get("date_modified") or r.get("date_published") or "",
        "UPDATED_LABEL": cairo_date(r.get("updated_at") or r.get("published_at") or r.get("created_at")),
        "READ_LABEL": read_label(r["read_minutes"]),
        "TOC": "".join("<li>" + x + "</li>" for x in r["toc"]),
        "VIDEO_ID": r["video_id"], "HERO_ALT": r["hero_alt"], "NUMS": r["nums"], "BODY": lite_youtube(r["body_html"] + faq_block(r)), "CTA": cta(r),
        "RELATED": "".join('<li><a href="%s">%s</a></li>' % (h, t) for h, t in r["related"]),
        "SHARE_WA": "https://wa.me/?text=" + quote(r["share_title"] + " | " + SITE_NAME + " " + r["canonical"], safe=""),
        "SHARE_TG": ("https://t.me/share/url?url=" + quote(r["canonical"], safe="") +
                     "&text=" + quote(r["share_title"] + " | " + SITE_NAME, safe="")),
        "SHARE_FB": "https://www.facebook.com/sharer/sharer.php?u=" + quote(r["canonical"], safe=""),
        "SHARE_X": ("https://twitter.com/intent/tweet?url=" + quote(r["canonical"], safe="") +
                    "&text=" + quote(r["share_title"] + " | " + SITE_NAME, safe="")),
        "SHARE_LI": "https://www.linkedin.com/sharing/share-offsite/?url=" + quote(r["canonical"], safe=""),
    }
    out = tpl
    for k, v in vals.items():
        out = out.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", out)
    if left:
        raise SystemExit("template tokens left unfilled: %s" % sorted(set(left)))
    return out


def new_page_blocker(row, slug, frozen, allow_create):
    """Why a published row must not get a new page, or '' when it may.

    A page is only created on purpose (`--create`), only for a slug that is a
    safe URL, only for a body with real text, and never for a frozen page.
    """
    if not allow_create:
        return "creation not enabled"
    if slug in frozen:
        return "frozen: %s" % frozen[slug]
    if not re.match(r"^[a-z0-9][a-z0-9-]{1,80}$", slug):
        return "slug is not a safe URL"
    if len(plain(row.get("body_ar") or "")) < 200:
        return "body is too short for a page"
    if not (row.get("title_ar") or "").strip():
        return "row has no Arabic title"
    return ""


def main():
    check = "--check" in sys.argv
    allow_create = "--create" in sys.argv
    tpl = open(TPL_PATH, encoding="utf-8").read()
    rows = fetch_rows()
    if not rows:
        raise SystemExit("no published rows returned by supabase")
    changed, same, skipped, created = [], [], [], []
    frozen = frozen_slugs()
    for row in rows:
        slug = row.get("slug") or ""
        path = os.path.join(ROOT, "articles", slug, "index.html")
        if not slug:
            skipped.append(("(no slug)", "row without a slug"))
            continue
        if not (row.get("body_ar") or "").strip():
            skipped.append((slug, "row body is empty"))
            continue
        if not os.path.exists(path):
            why = new_page_blocker(row, slug, frozen, allow_create)
            if why:
                skipped.append((slug, "no page at articles/%s/index.html (%s)" % (slug, why)))
                continue
            created.append(slug)
            if not check:
                os.makedirs(os.path.dirname(path), exist_ok=True)
        if slug in frozen:
            skipped.append((slug, "frozen: %s" % frozen[slug]))
            continue
        out = add_breadcrumb(digits(hero_picture(render(record(row), tpl))), "articles/%s" % slug)
        out = jsonld.apply_html("articles/%s/index.html" % slug, out)
        old = ""
        if os.path.exists(path):
            old = open(path, encoding="utf-8").read()
        if out == old:
            same.append(slug)
            continue
        changed.append(slug)
        if not check:
            open(path, "w", encoding="utf-8").write(out)
    index_change = stamp_index(rows, check)
    cards_added = stamp_cards(rows, check)
    home_change = stamp_home_articles(rows, check)
    sitemap_change = stamp_sitemap(rows, check)
    print("pages identical: %d" % len(same))
    if created:
        print("pages created: %d%s" % (len(created), " (not written, --check)" if check else ""))
        for s in created:
            print("   + %s" % s)
    print("pages changed: %d%s" % (len(changed), " (not written, --check)" if check else ""))
    for s in changed:
        print("   ~ %s" % s)
    if index_change:
        print("   ~ %s" % index_change)
    if cards_added:
        print("   + %s (new card)" % ", ".join(cards_added))
    if home_change:
        print("   ~ index.html (newest three articles)")
    if sitemap_change:
        print("   ~ sitemap.xml (%d entries)" % len(sitemap_change))
    print("skipped: %d" % len(skipped))
    for s, why in skipped:
        print("   - %s: %s" % (s, why))
    if not check and "--with-site-sync" in sys.argv:
        # صريح ومقصود، مش أثر جانبي: الافتراضي إن المولّد ده بيكتب المقالات
        # وarticles/index.html بس. صفحات بلوكات اللوحة (index, founder, book,
        # legal/*, apps/*) ليها مولّدها المستقل `_cms/sync_pages.py`.
        try:
            import sync_pages as site_sync
            site_sync.main([])
        except Exception as exc:
            print("site sync skipped: %s" % exc)
    if check and (changed or index_change or sitemap_change):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
