#!/usr/bin/env python3
"""Offline site check: broken internal links, missing local assets, images without alt.
Run from the repo root:  python3 scripts/check-site.py
Writes a short report to stdout. Exit code 1 if anything is broken."""
import os, re, sys, glob
from urllib.parse import urlparse, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "medadlegal.github.io"
pages = [f for f in glob.glob(os.path.join(ROOT, "**/*.html"), recursive=True)
         if "/_" not in f.replace(ROOT, "") and "/node_modules/" not in f]
broken, noalt = [], []

def exists(path):
    p = path.rstrip("/")
    return any(os.path.exists(os.path.join(ROOT, x)) for x in (p, p + ".html", p + "/index.html"))

for f in pages:
    rel = os.path.relpath(f, ROOT)
    html = open(f, encoding="utf-8", errors="ignore").read()
    html_nodata = re.sub(r"data:[a-z/+.-]+;base64,[A-Za-z0-9+/=]+", "DATA", html)
    for m in re.finditer(r'<img\b[^>]*>', html_nodata):
        if not re.search(r'\balt=', m.group(0)):
            noalt.append((rel, m.group(0)[:90]))
    for m in re.finditer(r'(?:href|src)="([^"#?][^"]*)"', html_nodata):
        u = m.group(1)
        if "$" in u or "{" in u or u.startswith(("mailto:", "tel:", "javascript:", "data:", "DATA")):
            continue
        pu = urlparse(u)
        if pu.scheme in ("http", "https"):
            if pu.netloc != HOST:
                continue
            path = pu.path
        elif pu.scheme:
            continue
        elif u.startswith("/"):
            path = pu.path
        else:
            path = os.path.normpath(os.path.join("/" + os.path.dirname(rel), pu.path))
        path = unquote(path).lstrip("/")
        if path == "" or exists(path):
            continue
        broken.append((rel, u))

# قوالب مش متعوّضة: أي {s} أو {{ }} فاضلة في صفحة منشورة معناها إن الرابط أو الصورة
# هتتطلب 404 من غير ما حد ياخد باله. الكشف هنا بيمنع تكرار مشكلة صور المقالات.
placeholder = []
for r in pages:
    try:
        t = open(os.path.join(ROOT, r), encoding="utf-8").read()
    except OSError:
        continue
    if "{s}" in t:
        placeholder.append((r, "{s}"))

print("pages scanned:", len(pages))
print("unresolved placeholders:", len(placeholder))
for r, t in sorted(set(placeholder)):
    print("  ", r, t)
print("broken internal links/assets:", len(broken))
for r, u in sorted(set(broken)):
    print("  ", r, "->", u)
print("images without alt:", len(noalt))
for r, t in noalt[:50]:
    print("  ", r, t)
sys.exit(1 if (broken or placeholder) else 0)
