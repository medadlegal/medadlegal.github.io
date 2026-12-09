"""Post-processing shared by the one-off site passes and build_articles.py.
- digits(): Arabic-Indic digits -> Latin digits (site rule: Latin digits everywhere)
- add_breadcrumb(): adds BreadcrumbList JSON-LD to a page that has none
"""
import json, re

BASE = "https://medadlegal.github.io"
_TR = {**{0x0660 + i: ord("0") + i for i in range(10)}, **{0x06F0 + i: ord("0") + i for i in range(10)}}
SECTIONS = {"legal": "مجالات العمل", "articles": "المقالات"}


def digits(s):
    return s.translate(_TR)


def _title(html):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    t = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""
    if not t:
        m = re.search(r"<title>(.*?)</title>", html, re.S)
        t = m.group(1).split("|")[0].strip() if m else ""
    return t


def add_breadcrumb(html, path):
    """path like 'legal/civil' or 'articles/khul-egypt' or 'founder'."""
    if "BreadcrumbList" in html or not path:
        return html
    parts = path.strip("/").split("/")
    items = [("الرئيسية", BASE + "/")]
    if len(parts) > 1 and parts[0] in SECTIONS:
        items.append((SECTIONS[parts[0]], "%s/%s/" % (BASE, parts[0])))
    items.append((re.sub(r"\s+", " ", _title(html)) or parts[-1], "%s/%s/" % (BASE, "/".join(parts))))
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                                for i, (n, u) in enumerate(items)]}
    tag = '<script type="application/ld+json">%s</script>' % json.dumps(data, ensure_ascii=False)
    return html.replace("</head>", tag + "</head>", 1)
