#!/usr/bin/env python3
"""Remove the temporary rating: the visible block on the home page and the
aggregateRating in the structured data.

Added 2026-12-10 for a one-night test at Mahmoud's request. This is the single
undo step:

    python3 _cms/drop_rating.py
    git add index.html && git commit -m "seo: remove the temporary rating"
    git push

It deletes exactly three things from index.html and nothing else:
  * the aggregateRating property on the LegalService node in the JSON-LD,
  * the <style id="temp-rating-css"> block,
  * the <div class="temp-rating"> block and its TEMPORARY comment.
Running it twice is safe.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'index.html')

COMMENT = re.compile(r'<!-- TEMPORARY RATING BLOCK.*?-->\n?', re.S)
HEAD_COMMENT = re.compile(r'<!-- TEMPORARY TEST.*?-->\n?', re.S)
STYLE = re.compile(r'<style id="temp-rating-css">.*?</style>\n?', re.S)
VISIBLE = re.compile(r'<div class="temp-rating".*?</div>\n?', re.S)


def main():
    html = open(PAGE, encoding='utf-8').read()
    changed = []

    m = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', html, re.S)
    if m:
        data = json.loads(m.group(2))
        removed = False
        for node in data.get('@graph', [data]):
            if node.get('@type') == 'LegalService' and 'aggregateRating' in node:
                node.pop('aggregateRating')
                removed = True
        if removed:
            html = (html[:m.start()] + m.group(1) + json.dumps(data, ensure_ascii=False)
                    + m.group(3) + html[m.end():])
            changed.append('aggregateRating')

    for name, pattern in (('comment', COMMENT), ('head comment', HEAD_COMMENT),
                          ('style', STYLE), ('visible block', VISIBLE)):
        html, n = pattern.subn('', html)
        if n:
            changed.append(name)

    if not changed:
        print('nothing to remove; the temporary rating is already gone')
        return 0
    open(PAGE, 'w', encoding='utf-8').write(html)
    print('removed: %s' % ', '.join(changed))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
