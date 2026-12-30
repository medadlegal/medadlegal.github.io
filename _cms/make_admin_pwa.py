#!/usr/bin/env python3
"""Build /admin/index.html: the installable admin app (PWA).

The dashboard already lives in app.html. Instead of keeping two copies of the
dashboard code by hand, this script derives /admin/index.html from app.html:

  * adds the PWA head tags (manifest, theme colour, apple icons, noindex)
  * adds /admin/admin-mobile.css and /admin/admin-mobile.js (the mobile layer)
  * registers /admin/sw.js with scope /admin/ (the public site never sees it)

Nothing in app.html or in any public page changes: the generated file is a new
route that only the admin uses.

Run after any change to app.html:   python3 _cms/make_admin_pwa.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "app.html")
OUT_DIR = os.path.join(ROOT, "admin")
OUT = os.path.join(OUT_DIR, "index.html")

HEAD_BEGIN = "<!-- admin-pwa:head:begin -->"
HEAD_END = "<!-- admin-pwa:head:end -->"
BODY_BEGIN = "<!-- admin-pwa:body:begin -->"
BODY_END = "<!-- admin-pwa:body:end -->"

HEAD_BLOCK = HEAD_BEGIN + """
<meta name="robots" content="noindex,nofollow">
<script>/* the installed app always opens on the dashboard */
if (!location.hash || location.hash === "#" || location.hash === "#/") {
  try { history.replaceState(null, "", "/admin/#/admin"); } catch (e) {}
}</script>
<meta name="theme-color" content="#321923">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="مِداد">
<link rel="manifest" href="/admin/manifest.webmanifest">
<link rel="apple-touch-icon" href="/admin/icon-192.png">
<link rel="stylesheet" href="/admin/admin-mobile.css">
""" + HEAD_END

BODY_BLOCK = BODY_BEGIN + """
<script src="/admin/admin-mobile.js" defer></script>
<script src="/admin/admin-push.js" defer></script>
<script src="/admin/admin-search.js" defer></script>
<script>
if ("serviceWorker" in navigator) {
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("/admin/sw.js", { scope: "/admin/" }).catch(function () {});
  });
}
</script>
""" + BODY_END

TITLE = "مِداد — لوحة التحكم"


def strip_blocks(html):
    for begin, end in ((HEAD_BEGIN, HEAD_END), (BODY_BEGIN, BODY_END)):
        html = re.sub(re.escape(begin) + r".*?" + re.escape(end) + r"\n?", "", html, flags=re.S)
    return html


def build(src_html):
    html = strip_blocks(src_html)

    # app.html carries the public site's manifest. In the admin copy it must go:
    # the browser uses the first manifest it meets, and the site manifest would
    # replace the admin one (start_url "/", display "browser") and break the
    # installed dashboard app. HEAD_BLOCK adds /admin/manifest.webmanifest below.
    html = re.sub(r'<link rel="manifest" href="/site\.webmanifest">\s*', "", html)

    # title
    html, n = re.subn(r"<title>.*?</title>", "<title>" + TITLE + "</title>", html, count=1, flags=re.S)
    if not n:
        raise SystemExit("no <title> found in app.html")

    # the admin page talks to the publish Worker: allow it in connect-src for
    # this copy only (the public pages keep their own CSP untouched)
    html = html.replace(
        "connect-src 'self' https://xwkyiuuxccdrnipveoto.supabase.co",
        "connect-src 'self' https://xwkyiuuxccdrnipveoto.supabase.co "
        "https://medad-publish.elatsh.workers.dev", 1)

    # canonical: the admin page is not the homepage
    html = re.sub(r'<link rel="canonical" href="[^"]*">',
                  '<link rel="canonical" href="https://medadlegal.github.io/admin/">',
                  html, count=1)

    # the article editor: app.html carries these tags in its <head>, but the
    # dashboard must keep the editor even if a rewrite of app.html drops them
    # (that happened once). Add them here only when they are missing, so the
    # generated page never loads the editor twice.
    if "rich-editor.js" not in html:
        editor_tags = (
            '<link rel="stylesheet" href="/admin/rich-editor.css?v=4">'
            '<script src="/admin/vendor/medad-docx.js?v=2" defer></script>'
            '<script src="/admin/rich-editor.js?v=5" defer></script>')
        at = html.find("</head>")
        html = html[:at] + editor_tags + "\n" + html[at:]

    at = html.find("</head>")
    if at < 0:
        raise SystemExit("no </head> in app.html")
    html = html[:at] + HEAD_BLOCK + "\n" + html[at:]

    # the last </body> is the document's own: an earlier one may sit inside a JS string
    at = html.rfind("</body>")
    if at < 0:
        raise SystemExit("no </body> in app.html")
    html = html[:at] + BODY_BLOCK + "\n" + html[at:]

    banner = ("<!-- تم توليد الملف ده من app.html بالأمر: python3 _cms/make_admin_pwa.py\n"
              "     ما تعدلوش بإيدك: عدّل app.html أو admin-mobile.* ثم أعد التوليد. -->\n")
    return banner + html


def main():
    if not os.path.exists(SRC):
        raise SystemExit("missing app.html")
    src = open(SRC, encoding="utf-8").read()
    out = build(src)
    os.makedirs(OUT_DIR, exist_ok=True)
    old = ""
    if os.path.exists(OUT):
        old = open(OUT, encoding="utf-8").read()
    if old == out:
        print("admin/index.html already up to date (%d bytes)" % len(out))
        return 0
    open(OUT, "w", encoding="utf-8").write(out)
    print("wrote admin/index.html (%d bytes, from app.html %d bytes)" % (len(out), len(src)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
