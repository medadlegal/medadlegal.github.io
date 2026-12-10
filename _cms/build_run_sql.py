#!/usr/bin/env python3
"""Generate run-sql.html: the review SQL file in a copyable textarea.

Temporary helper so the office can copy the migration on a phone instead of
opening the raw GitHub file. The page body is read from sql/06-review-submissions.sql
at build time, so it always shows the current file, never a copy of the text.

The page is deliberately unlisted: noindex,nofollow, no link to it anywhere,
and it is not in sitemap.xml. Delete this script and the page together once the
migration has been run.

Usage:
  python3 _cms/build_run_sql.py          # write run-sql.html if it changed
  python3 _cms/build_run_sql.py --check  # report only
"""
import html
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

SQL_REL = 'sql/06-review-submissions.sql'
OUT_REL = 'run-sql.html'

TEMPLATE = '''<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>تشغيل ملف التقييمات</title>
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="referrer" content="no-referrer">
<style>
:root{{--bg:#241019;--surface:#2e1620;--ink:#f6efe6;--soft:#c9b8a8;--gold:#c19a5b;--line:#4a2b36}}
*{{box-sizing:border-box}}
html,body{{margin:0;padding:0;background:var(--bg);color:var(--ink)}}
body{{font-family:"Cairo","Segoe UI",Tahoma,system-ui,sans-serif;line-height:1.85;padding:18px 16px 40px}}
main{{max-width:760px;margin:0 auto}}
h1{{font-size:1.35rem;margin:6px 0 10px}}
.lead{{font-size:1rem;color:var(--soft);margin:0 0 14px}}
ol{{margin:0 0 18px;padding-inline-start:20px;color:var(--soft);font-size:.95rem}}
ol li{{margin:0 0 6px}}
button{{display:block;width:100%;font:inherit;font-size:1.12rem;font-weight:700;color:#241019;background:var(--gold);border:0;border-radius:12px;padding:16px 18px;cursor:pointer}}
button:active{{transform:translateY(1px)}}
.msg{{min-height:1.6em;font-size:.95rem;margin:10px 0 0;color:var(--soft)}}
.msg.ok{{color:#8fd6a4}}
.msg.warn{{color:#f0c07a}}
textarea{{width:100%;height:46vh;min-height:260px;margin:14px 0 8px;padding:12px;border:1px solid var(--line);border-radius:12px;background:#1b0c14;color:#efe4d6;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12.5px;line-height:1.6;direction:ltr;text-align:left;white-space:pre;overflow:auto;-webkit-user-select:all;user-select:all}}
.meta{{font-size:.82rem;color:var(--soft);margin:0}}
a{{color:var(--gold)}}
</style></head>
<body><main>
<h1>تشغيل ملف التقييمات</h1>
<p class="lead">انسخ الملف كله من الصندوق تحت، والصقه في <b>Supabase → SQL Editor</b>، واضغط <b>Run</b> مرة واحدة.</p>
<ol>
<li>اضغط زر «نسخ الملف» تحت.</li>
<li>افتح مشروع مِداد في Supabase، واختار SQL Editor، واضغط New query.</li>
<li>الصق في الصندوق الفاضي، واضغط Run.</li>
<li>لو ظهر «Success. No rows returned» يبقى تمام، والملف آمن لو اتشغّل تاني.</li>
</ol>
<button type="button" id="copy">نسخ الملف</button>
<p class="msg" id="msg" role="status" aria-live="polite"></p>
<textarea id="sql" readonly spellcheck="false" dir="ltr" aria-label="SQL">{sql}</textarea>
<p class="meta">عدد الأسطر: {lines} · نسخة الملف: {stamp}</p>
</main>
<script>
(function(){{
  var ta=document.getElementById('sql'),msg=document.getElementById('msg'),btn=document.getElementById('copy');
  function say(t,cls){{msg.textContent=t;msg.className='msg '+(cls||'');}}
  function ok(){{say('تم نسخ الملف. الصقه في Supabase SQL Editor واضغط Run.','ok');}}
  function selectAll(){{ta.focus();ta.select();if(ta.setSelectionRange){{ta.setSelectionRange(0,ta.value.length);}}}}
  function fallback(){{
    selectAll();
    var done=false;
    try{{done=document.execCommand('copy');}}catch(e){{done=false;}}
    if(done){{ok();}}
    else{{say('النسخ التلقائي مش متاح على المتصفح ده. النص كله محدد الآن: اضغط عليه مطولًا واختار «نسخ».','warn');}}
  }}
  btn.addEventListener('click',function(){{
    if(navigator.clipboard&&navigator.clipboard.writeText){{
      navigator.clipboard.writeText(ta.value).then(ok,fallback);
    }}else{{fallback();}}
  }});
  ta.addEventListener('click',selectAll);
}})();
</script>
</body></html>
'''


def stamp():
    """Date of the last commit that touched the SQL file, else its mtime."""
    try:
        out = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', SQL_REL],
                             cwd=ROOT, text=True, capture_output=True)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    import datetime
    return datetime.date.fromtimestamp(
        os.path.getmtime(os.path.join(ROOT, SQL_REL))).isoformat()


def build(check=False):
    """Write run-sql.html from the SQL file. Returns True when it changed."""
    sql_path = os.path.join(ROOT, SQL_REL)
    with open(sql_path, encoding='utf-8') as fh:
        sql = fh.read()
    body = html.escape(sql, quote=False)
    page = TEMPLATE.format(sql=body, lines=sql.count('\n') + (0 if sql.endswith('\n') else 1),
                           stamp=stamp())
    out_path = os.path.join(ROOT, OUT_REL)
    old = ''
    if os.path.exists(out_path):
        with open(out_path, encoding='utf-8') as fh:
            old = fh.read()
    if old == page:
        print('run-sql.html is current (%d lines of SQL)' % sql.count('\n'))
        return False
    if check:
        print('run-sql.html is out of date')
        return True
    with open(out_path, 'w', encoding='utf-8') as fh:
        fh.write(page)
    print('wrote run-sql.html from %s (%d lines)' % (SQL_REL, sql.count('\n')))
    return True


if __name__ == '__main__':
    build(check='--check' in sys.argv[1:])
