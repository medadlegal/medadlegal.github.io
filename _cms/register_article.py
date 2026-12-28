#!/usr/bin/env python3
"""سجّل مقال منشور في جدول articles، عشان يظهر في تاب «المقالات» في اللوحة.

بيقرا صفحة المقال المنشورة نفسها (articles/<slug>/index.html) وبيبني منها الصف،
وبيدخل بس لو الـslug مش موجود. مابيعدّلش ومابيمسحش أي صف موجود.

الاستخدام:
  SUPABASE_SERVICE_KEY=... python3 _cms/register_article.py mirath-egypt [--dry-run]
"""
import io, json, os, re, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "_cms"))
SB = os.environ.get("SUPABASE_URL", "https://xwkyiuuxccdrnipveoto.supabase.co")


def one(pattern, html, flags=re.S, group=1):
    m = re.search(pattern, html, flags)
    return m.group(group).strip() if m else ""


def plain(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", s).strip()


def build_row(slug):
    page_path = os.path.join(ROOT, "articles", slug, "index.html")
    if not os.path.exists(page_path):
        raise SystemExit("no published page for %s" % slug)
    html = io.open(page_path, encoding="utf-8").read()

    title = plain(one(r"<h1[^>]*>(.*?)</h1>", html))
    seo_title = plain(one(r"<title>(.*?)</title>", html))
    seo_desc = one(r'<meta[^>]*name="description"[^>]*content="([^"]*)"', html) or \
        one(r'<meta[^>]*content="([^"]*)"[^>]*name="description"', html)

    body = one(r'<div class="abody">(.*?)</div>\s*<div class="cta-box', html)
    toc = [plain(x) for x in re.findall(r"<ol>(.*?)</ol>", one(r'<div class="toc">(.*?)</div>', html), re.S)[0:1]
           for x in re.findall(r"<li>(.*?)</li>", x, re.S)] if '<div class="toc">' in html else []
    faq = [{"q": plain(q), "a": plain(a)} for q, a in
           re.findall(r'<p class="qa">\s*<strong>(.*?)</strong>(.*?)</p>', body, re.S)]
    kicker = plain(one(r'<div class="kick">(.*?)</div>', html))
    published_at = one(r'"datePublished"\s*:\s*"([^"]+)"', html)
    minutes = one(r"قراءة\s*([0-9]+)\s*دقائق", html)

    # نص الكارت من فهرس المقالات (نفس اللي الزائر بيشوفه)
    excerpt = ""
    idx = os.path.join(ROOT, "articles", "index.html")
    if os.path.exists(idx):
        cards = io.open(idx, encoding="utf-8").read()
        m = re.search(r'<a class="acard"[^>]*href="[^"]*/articles/%s/"[^>]*>(.*?)</a>' % re.escape(slug), cards, re.S)
        if m:
            excerpt = plain(one(r"<p>(.*?)</p>", m.group(1)))

    try:
        import build_articles as ba
        category = ba.CATEGORY_BY_SLUG.get(slug, "")
    except Exception:
        category = ""

    row = {
        "slug": slug,
        "title_ar": title,
        "seo_title_ar": seo_title,
        "seo_desc_ar": seo_desc,
        "kicker_ar": kicker,
        "body_ar": body,
        "toc_ar": toc,
        "faq_ar": faq,
        "excerpt_ar": excerpt,
        "image_path": "../../assets/img/thumbs/%s.jpg" % slug,
        "published_at": published_at,
        "read_minutes_ar": minutes,
        "mins": int(minutes) if minutes.isdigit() else None,
        "category": category,
        "published": True,
        "status": "published",
        "video_id": "",
        "related": [],
        "sources_ar": {},
    }
    return {k: v for k, v in row.items() if v not in ("", None, [], {}) or k in ("slug", "published", "status")}


def api(path, key, method="GET", payload=None):
    url = SB + "/rest/v1/" + path
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "apikey": key, "Authorization": "Bearer " + key,
        "Content-Type": "application/json", "Prefer": "return=minimal"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, r.read().decode("utf-8", "ignore")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if not args:
        raise SystemExit("usage: register_article.py <slug> [--dry-run]")
    slug = args[0]
    row = build_row(slug)
    print("row fields:", sorted(row))
    print("title:", row.get("title_ar"))
    print("category:", row.get("category"), "| minutes:", row.get("mins"), "| toc:", len(row.get("toc_ar") or []),
          "| faq:", len(row.get("faq_ar") or []), "| body chars:", len(row.get("body_ar") or ""))
    if dry:
        print("dry run, nothing written")
        return

    key = (os.environ.get("SUPABASE_SERVICE_KEY") or "").strip()
    if not key:
        raise SystemExit("SUPABASE_SERVICE_KEY is not set")

    st, body = api("articles?select=slug&slug=eq." + urllib.parse.quote(slug), key)
    if st == 200 and slug in body:
        print("already registered, nothing done")
        return
    st, body = api("articles", key, "POST", row)
    print("insert status:", st, body[:200])


if __name__ == "__main__":
    main()
