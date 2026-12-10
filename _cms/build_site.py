#!/usr/bin/env python3
"""Copy the dashboard content into the static pages.

The pages already read the same values from Supabase in the browser
(assets/medad-cms.js). This script does the same thing on disk, so crawlers
and no-JavaScript visitors get the current text in the HTML itself.

Runs hourly from .github/workflows/cms-sync.yml, and by hand:

    python3 _cms/build_site.py            # write changed pages
    python3 _cms/build_site.py --check    # report only, write nothing
"""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cms_engine  # noqa: E402

URL = os.environ.get('SUPABASE_URL', 'https://xwkyiuuxccdrnipveoto.supabase.co')
KEY = os.environ.get('SUPABASE_ANON_KEY', 'sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR')


def fetch():
    req = urllib.request.Request(
        URL + '/rest/v1/rpc/public_content',
        data=b'{}',
        headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY,
                 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def to_seed(data):
    """Turn the public_content payload into the shape cms_engine.render wants."""
    blocks = {}
    for key, row in (data.get('blocks') or {}).items():
        blocks[key] = {
            'ar': row.get('ar') or '',
            'en': row.get('en') or '',
            'kind': row.get('kind') or 'text',
            'text_ar': row.get('text') or '',
            'page': key.split('.')[0],
            'label': 'الاهتمامات' if key == 'founder.interests' else '',
        }
    items = []
    for it in data.get('items') or []:
        items.append({'group': it.get('grp'), 'title_ar': it.get('title') or '',
                      'desc_ar': it.get('desc') or '', 'icon': it.get('icon') or '',
                      'link': it.get('link') or '', 'tag_ar': it.get('tag') or '',
                      'highlight': bool(it.get('highlight')), 'order': it.get('order') or 0,
                      'visible': True})
    faqs = [{'question_ar': f.get('q') or '', 'answer_ar': f.get('a') or '',
             'order': f.get('order') or 0, 'visible': True} for f in data.get('faqs') or []]
    reviews = [{'name': t.get('name') or '', 'role': t.get('role') or '',
                'quote': t.get('quote') or '', 'service': t.get('service') or '',
                'rating': t.get('rating'), 'source': t.get('source') or '',
                'featured': bool(t.get('featured')), 'order': t.get('order') or 0}
               for t in data.get('testimonials') or []]
    sections = [{'key': s.get('key'), 'order': s.get('order') or 0,
                 'visible': bool(s.get('visible'))} for s in data.get('sections') or []]
    return {'blocks': blocks, 'items': items, 'home_items': items,
            'faqs': faqs, 'sections': sections, 'reviews': reviews}


def main(argv):
    check_only = '--check' in argv
    data = to_seed(fetch())
    if not data['blocks']:
        print('public_content returned no blocks; nothing to do')
        return 1
    if check_only:
        before = {}
        for page in cms_engine.PAGES:
            with open(cms_engine.page_path(page), encoding='utf-8') as fh:
                before[page] = fh.read()
        cms_engine.render(data, write=False)
        print('check only: no files written')
        return 0
    cms_engine.render(data)
    print('rendered %d blocks, %d items, %d faqs' % (
        len(data['blocks']), len(data['items']), len(data['faqs'])))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
