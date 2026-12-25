#!/usr/bin/env python3
"""بيضيف سكربت medad-seo.js لكل صفحات الموقع (مرة واحدة لكل صفحة).
شغّله بعد ما تاخد الضوء الأخضر: python3 _cms/add_seo_include.py
بيتخطى admin/ لأن لوحة التحكم مش محتاجة عنوان من الجدول."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = '<script defer src="/assets/medad-seo.js?v=1"></script>'
SKIP_DIRS = {'admin', 'node_modules', '.git', '_cms'}
changed = 0
for base, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith('.')]
    for f in files:
        if not f.endswith('.html'):
            continue
        path = os.path.join(base, f)
        s = open(path, encoding='utf-8').read()
        if 'medad-seo.js' in s:
            continue
        i = s.lower().rfind('</body>')
        if i < 0:
            continue
        s = s[:i] + TAG + '\n' + s[i:]
        open(path, 'w', encoding='utf-8').write(s)
        changed += 1
print('pages updated:', changed)
