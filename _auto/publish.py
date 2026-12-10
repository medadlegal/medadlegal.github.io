#!/usr/bin/env python3
"""نشر المقال على الموقع: صفحة المقال + الصورة المصغرة + كارت في صفحة المقالات + sitemap + سجل.

بيستخدم نفس قالب الموقع (_cms/article.html) عن طريق build_articles، فالمقال بيطلع
بنفس شكل باقي المقالات، ومعاه JSON-LD وbreadcrumb وأسئلة شائعة.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "_cms"))
import build_articles  # noqa: E402
import jsonld  # noqa: E402
from seo_post import add_breadcrumb, digits  # noqa: E402

SITE = "https://medadlegal.github.io"
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def ar_date(iso):
    y, m, d = (iso or "")[:10].split("-")
    return "%d %s %s" % (int(d), AR_MONTHS[int(m) - 1], y)


def slugify_ok(slug):
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", slug or ""))


def sources_html(used_facts):
    out = []
    for f in used_facts:
        label = "قانون %s لسنة %s — المادة %s" % (f["law_no"], f["law_year"], f["article"])
        out.append('<li><a href="%s" rel="nofollow noopener" target="_blank">%s</a> (%s)</li>'
                   % (f["source_url"], label, f.get("topic", "")))
    return "\n".join(out)


def db_row(article, used_facts, today, video_id=""):
    """شكل السطر اللي build_articles بيتوقعه."""
    slug = article["slug"]
    return {
        "slug": slug,
        "title_ar": article["title"],
        "seo_title_ar": article.get("seo_title") or article["title"],
        "seo_desc_ar": article.get("seo_desc") or "",
        "kicker_ar": article.get("kicker") or "",
        "read_minutes_ar": article.get("read_minutes") or "",
        "share_title_ar": article.get("share_title") or article["title"],
        "toc_ar": article.get("toc") or [],
        "body_ar": article.get("body_html") or "",
        "faq_ar": article.get("faq") or [],
        "image_path": "../../assets/articles/%s.jpg" % slug,
        "video_id": video_id,
        "related": article.get("related") or [],
        "sources_ar": {
            "html": sources_html(used_facts),
            "note": "الروابط دي لنصوص القوانين المنشورة، والاقتباسات منقولة بالحرف.",
            "nums": "",
        },
        "published_at": today,
        "created_at": today,
        "updated_at": today,
    }


def render_page(article, used_facts, today, video_id=""):
    tpl = open(os.path.join(ROOT, "_cms", "article.html"), encoding="utf-8").read()
    row = db_row(article, used_facts, today, video_id)
    html = add_breadcrumb(digits(build_articles.render(build_articles.record(row), tpl)),
                          "articles/%s" % article["slug"])
    # نفس خطوة build_articles: مسار التنقل المرئي + الرسم الكامل للـ JSON-LD
    return jsonld.apply_html("articles/%s/index.html" % article["slug"], html)


def write_page(article, used_facts, today, video_id=""):
    slug = article["slug"]
    path = os.path.join(ROOT, "articles", slug, "index.html")
    if os.path.exists(path):
        raise SystemExit("المقال %s موجود بالفعل على الموقع — ممنوع الكتابة فوقه." % slug)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    html = render_page(article, used_facts, today, video_id)
    open(path, "w", encoding="utf-8").write(html)
    return path


def chrome_shot(html_path, out_png, width, height):
    chrome = os.environ.get("CHROME_PATH") or "/usr/bin/google-chrome"
    cmd = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
           "--force-device-scale-factor=1", "--virtual-time-budget=4000",
           "--window-size=%d,%d" % (width, height),
           "--screenshot=%s" % out_png, "file://" + html_path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(out_png):
        raise SystemExit("Chrome مصوّرش الصورة:\n%s\n%s" % (r.stdout[-800:], r.stderr[-800:]))
    return out_png


def render_thumb(slug, title, sub):
    """صورة مصغرة 1280x720 من قالب الموقع نفسه + نسخ webp للموبايل."""
    tpl_path = os.path.join(ROOT, "_cms", "thumb", "template.html")
    tpl = open(tpl_path, encoding="utf-8").read()
    esc = lambda s: (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    html = re.sub(r"<h1>.*?</h1>", "<h1>%s</h1>" % esc(title), tpl, flags=re.S)
    html = re.sub(r'<div class="sub">.*?</div>', '<div class="sub">%s</div>' % esc(sub), html, flags=re.S)
    tmp_html = os.path.join(ROOT, "_cms", "thumb", ".render-%s.html" % slug)
    open(tmp_html, "w", encoding="utf-8").write(html)
    out_dir = os.path.join(ROOT, "assets", "img", "thumbs")
    os.makedirs(out_dir, exist_ok=True)
    png = os.path.join(out_dir, "%s.png" % slug)
    jpg = os.path.join(out_dir, "%s.jpg" % slug)
    try:
        chrome_shot(tmp_html, png, 1280, 720)
    finally:
        os.remove(tmp_html)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", jpg], check=True)
    made = [jpg]
    hero_dir = os.path.join(ROOT, "assets", "articles")
    os.makedirs(hero_dir, exist_ok=True)
    hero = os.path.join(hero_dir, "%s.jpg" % slug)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", hero], check=True)
    made.append(hero)
    for w in (480, 960):
        webp = os.path.join(out_dir, "%s-%d.webp" % (slug, w))
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png,
                            "-vf", "scale=%d:-1" % w, "-quality", "80", webp],
                           capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(webp):
            made.append(webp)
    os.remove(png)
    return made


def insert_card(article, has_webp):
    slug = article["slug"]
    path = os.path.join(ROOT, "articles", "index.html")
    html = open(path, encoding="utf-8").read()
    if 'articles/%s/' % slug in html:
        return False
    img_attrs = 'src="../assets/img/thumbs/%s.jpg"' % slug
    if has_webp:
        img_attrs = ('srcset="../assets/img/thumbs/%(s)s-480.webp 480w, ../assets/img/thumbs/%(s)s-960.webp 960w" '
                     'sizes="(min-width:960px) 380px, (min-width:600px) 46vw, 92vw" ' % {"s": slug}) + img_attrs
    card = ('<a class="acard" href="%s/articles/%s/"><img %s alt="%s" width="1200" height="675" '
            'loading="lazy" decoding="async"><div class="acard-b"><h3>%s</h3><p>%s</p>'
            '<span class="acard-l">اقرأ المقال ←</span></div></a>'
            % (SITE, slug, img_attrs, article["title"].replace('"', "&quot;"),
               article["title"], article.get("seo_desc") or ""))
    if '<div class="acards">' not in html:
        raise SystemExit("مش لاقي قائمة الكروت في articles/index.html")
    html = html.replace('<div class="acards">', '<div class="acards">' + card, 1)
    open(path, "w", encoding="utf-8").write(html)
    return True


def touch_articles_index_date(today):
    path = os.path.join(ROOT, "articles", "index.html")
    html = open(path, encoding="utf-8").read()
    html = re.sub(r"(آخر تحديث:\s*)([^<]+)", lambda m: m.group(1) + ar_date(today), html, count=1)
    html = re.sub(r'("dateModified"\s*:\s*")[0-9-]+(")',
                  lambda m: m.group(1) + today + m.group(2), html, count=1)
    open(path, "w", encoding="utf-8").write(html)


def update_sitemap(article, today):
    path = os.path.join(ROOT, "sitemap.xml")
    xml = open(path, encoding="utf-8").read()
    loc = "%s/articles/%s/" % (SITE, article["slug"])
    if loc in xml:
        return False
    entry = ('<url><loc>%s</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq>'
             '<priority>0.8</priority></url>\n' % (loc, today))
    xml = xml.replace("</urlset>", entry + "</urlset>", 1)
    open(path, "w", encoding="utf-8").write(xml)
    return True


def append_changes(entry):
    path = os.path.join(ROOT, "CHANGES.md")
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n" + entry.strip() + "\n")


def write_run_log(today, data):
    d = os.path.join(ROOT, "_auto", "runs")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "%s.md" % today)
    open(path, "w", encoding="utf-8").write(data)
    return path


def supabase_insert(row):
    """اختياري: بيدخل المقال في جدول articles عشان يظهر في لوحة التحكم.
    محتاج SUPABASE_SERVICE_KEY في الـ Secrets. لو مش موجود، بينشر ستاتيك عادي."""
    key = (os.environ.get("SUPABASE_SERVICE_KEY") or "").strip()
    if not key:
        return "skipped (مفيش SUPABASE_SERVICE_KEY)"
    url = "https://xwkyiuuxccdrnipveoto.supabase.co/rest/v1/articles"
    payload = {
        "slug": row["slug"], "title_ar": row["title_ar"], "seo_title_ar": row["seo_title_ar"],
        "seo_desc_ar": row["seo_desc_ar"], "kicker_ar": row["kicker_ar"],
        "read_minutes_ar": row["read_minutes_ar"], "share_title_ar": row["share_title_ar"],
        "toc_ar": row["toc_ar"], "body_ar": row["body_ar"], "faq_ar": row["faq_ar"],
        "sources_ar": row["sources_ar"], "image_path": row["image_path"],
        "published": True, "published_at": row["published_at"],
    }
    req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"apikey": key, "Authorization": "Bearer " + key,
                                          "Content-Type": "application/json",
                                          "Prefer": "return=minimal"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return "ok (%s)" % r.status
    except Exception as e:  # noqa: BLE001 - السجل بس، مش هنوقف النشر
        return "failed: %s" % str(e)[:200]
