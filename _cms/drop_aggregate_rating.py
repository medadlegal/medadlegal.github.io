#!/usr/bin/env python3
"""Remove the temporary aggregateRating from the home page structured data.

Mahmoud asked for a 4.8 / 35 rating to be added as a test and then chose to
keep it. This is the one-command undo:

    python3 _cms/drop_aggregate_rating.py     # edit index.html
    git add index.html && git commit -m "seo: drop the aggregateRating"

It removes the aggregateRating property from the LegalService node and the
TEMPORARY comment above the structured-data block, and nothing else. Running it
twice is safe.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'index.html')
COMMENT = re.compile(r'<!-- TEMPORARY[^>]*?-->\n?')


def main():
    html = open(PAGE, encoding='utf-8').read()
    m = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', html, re.S)
    if not m:
        print('no structured data block found; nothing to do')
        return 1
    data = json.loads(m.group(2))
    removed = False
    for node in data.get('@graph', [data]):
        if node.get('@type') == 'LegalService' and 'aggregateRating' in node:
            node.pop('aggregateRating')
            removed = True
    if not removed:
        print('no aggregateRating on the LegalService node; nothing to do')
        return 0
    out = html[:m.start()] + m.group(1) + json.dumps(data, ensure_ascii=False) + m.group(3) + html[m.end():]
    out = COMMENT.sub('', out)
    open(PAGE, 'w', encoding='utf-8').write(out)
    print('aggregateRating removed from index.html')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
