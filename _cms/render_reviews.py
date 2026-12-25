#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يرسم تقييمات الصفحة الرئيسية من نفس مصدر صفحة /reviews/ (جدول testimonials).

الصفحة الرئيسية كانت فيها كارت تقييم مكتوب بالإيد في الـHTML، وصفحة /reviews/
بتقرا من القاعدة — فكان ممكن الاتنين يختلفوا. السكربت ده بياخد نفس اللي بياخده
public_content (نفس اللي assets/medad-cms.js بيرسمه في المتصفح) ويكتبه في الـHTML
الثابت، عشان الصفحة تفضل صح من غير جافاسكريبت وللمحركات، وتتحدث لوحدها.

قاعدة العرض (زي medad-cms.js بالحرف):
  - التقييمات المنشورة اللي فيها نص.
  - لو فيه «مميز» بيتعرض هو بس، وإلا كلهم.
  - بحد أقصى ٣.
  - نص بس: نجوم + التقييم + الاسم + الصفة/الخدمة. مفيش صور ولا روابط.

التشغيل: python3 _cms/render_reviews.py [--check]
  --check  يرجع 1 لو الملف محتاج تحديث من غير ما يكتب (للاستخدام في CI).
"""
import html
import json
import os
import re
import sys
import urllib.request

SITE = "https://medadlegal.github.io"
SB_URL = os.environ.get("SUPABASE_URL", "https://xwkyiuuxccdrnipveoto.supabase.co").rstrip("/")
SB_KEY = os.environ.get("SUPABASE_ANON_KEY", "sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR")
CAP = 3
TARGET = "index.html"
MARKER = 'data-cms-list="testimonials"'


def fetch_testimonials():
    req = urllib.request.Request(
        SB_URL + "/rest/v1/rpc/public_content",
        data=b"{}",
        headers={
            "apikey": SB_KEY,
            "Authorization": "Bearer " + SB_KEY,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data.get("testimonials") or []


def esc(s):
    return html.escape((s or "").strip(), quote=True)


def stars(rating):
    return "\u2605" * int(rating) + "\u2606" * (5 - int(rating))


def card(t):
    rating = t.get("rating")
    out = ['<div class="card"']
    if t.get("id"):
        out.append(' data-rev-id="%s"' % esc(t["id"]))
    out.append('>')
    if isinstance(rating, (int, float)) and 0 < rating <= 5:
        n = int(rating)
        out.append(
            '<p aria-label="%d من 5" class="rev-home-stars" '
            'style="margin:0 0 10px;display:flex;align-items:center;gap:8px;line-height:1">'
            '<span aria-hidden="true" style="color:#B18A55;letter-spacing:2px;font-size:1rem">%s</span>'
            '<span style="font-size:.9rem;color:var(--ink-soft)">%d من 5</span></p>'
            % (n, stars(n), n)
        )
    out.append(
        '<blockquote style="margin:0 0 10px;line-height:1.9">%s</blockquote>'
        % esc(t.get("quote"))
    )
    name = (t.get("name") or "").strip()
    meta = " \u00b7 ".join([x for x in [(t.get("role") or "").strip(), (t.get("service") or "").strip()] if x])
    if name or meta:
        out.append("<footer>")
        if name:
            out.append("<b>%s</b>" % esc(name))
        if name and meta:
            out.append('<span style="margin:0 .35em;opacity:.6">\u2014</span>')
        if meta:
            out.append(esc(meta))
        out.append("</footer>")
    out.append("</div>")
    return "".join(out)


def pick(rows):
    rows = [t for t in rows if (t.get("quote") or "").strip()]
    featured = [t for t in rows if t.get("featured")]
    return (featured or rows)[:CAP]


def inner_span(s, start):
    """يرجع (start,end) لمحتوى أول <div> يبدأ عند start."""
    open_end = s.index(">", start) + 1
    depth = 1
    i = open_end
    for m in re.finditer(r"<(/?)div\b", s[open_end:]):
        if m.group(1):
            depth -= 1
            if depth == 0:
                return open_end, open_end + m.start()
        else:
            depth += 1
    raise SystemExit("مش لاقي نهاية الحاوية")


def main():
    check = "--check" in sys.argv
    rows = pick(fetch_testimonials())
    new_inner = "".join(card(t) for t in rows)
    with open(TARGET, encoding="utf-8") as fh:
        page = fh.read()
    i = page.find(MARKER)
    if i < 0:
        raise SystemExit("مفيش حاوية تقييمات في " + TARGET)
    start = page.rfind("<div", 0, i)
    a, b = inner_span(page, start)
    if page[a:b] == new_inner:
        print("التقييمات مطابقة للقاعدة — مفيش تغيير.")
        return 0
    if check:
        print("التقييمات مختلفة عن القاعدة — الملف محتاج تحديث.")
        return 1
    page = page[:a] + new_inner + page[b:]
    with open(TARGET, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("اتكتبت %d تقييمات من القاعدة في %s" % (len(rows), TARGET))
    return 0


if __name__ == "__main__":
    sys.exit(main())
