#!/usr/bin/env python3
"""Refresh the static pages from the dashboard content.

The pages already read these values from Supabase in the browser
(assets/medad-cms.js). This script does the same thing on disk, so crawlers and
no-JavaScript visitors get the current text inside the HTML itself.

It is called from _cms/build_articles.py, which the existing publish-articles
job already runs every 15 minutes. That keeps the crawler-facing HTML fresh
without adding a workflow file.

Rules it keeps:
  * if the CMS tables do not exist yet (the read function answers 404) it
    writes nothing and exits 0, so the scheduled job never goes red
  * if the read fails for any other reason it also leaves the pages alone
  * it only commits the three page files, and only when they really changed
  * it never deletes a page and never touches articles/

Usage:
  python3 _cms/sync_pages.py            # write changed pages (no commit)
  python3 _cms/sync_pages.py --check    # report only, write nothing
  python3 _cms/sync_pages.py --commit   # write, then commit + push the pages
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

PAGES = ('index.html', 'founder/index.html', 'book/index.html')
# Generated helpers that are rebuilt from a file on disk rather than from the
# dashboard content, so they stay current even when Supabase is unreachable.
HELPERS = ('run-sql.html',)


def ensure_deps():
    """The runner installs no packages and the workflow has no pip step."""
    try:
        import bs4  # noqa: F401
        import lxml  # noqa: F401
        return
    except Exception:
        print('installing beautifulsoup4 + lxml for this run')
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet',
                        'beautifulsoup4', 'lxml'], check=False)


def fetch():
    """Return the public_content payload, or None when the tables are absent."""
    url = os.environ.get('SUPABASE_URL', 'https://xwkyiuuxccdrnipveoto.supabase.co')
    key = os.environ.get('SUPABASE_ANON_KEY', 'sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR')
    req = urllib.request.Request(
        url.rstrip('/') + '/rest/v1/rpc/public_content',
        data=b'{}',
        headers={'apikey': key, 'Authorization': 'Bearer ' + key,
                 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.load(res)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            print('the CMS tables are not in the database yet (404); pages left as they are')
            return None
        print('public_content answered HTTP %s; pages left as they are' % exc.code)
        return None
    except Exception as exc:
        print('public_content unreachable (%s); pages left as they are' % exc)
        return None


def commit_pages(files=PAGES, message='site: refresh the pages from the dashboard content'):
    """Commit and push the given files when they changed. CI only."""
    def git(*args):
        return subprocess.run(['git'] + list(args), cwd=ROOT, text=True,
                              capture_output=True)

    status = git('status', '--porcelain', '--', *files)
    if status.returncode != 0:
        print('git status failed: %s' % status.stderr.strip())
        return
    if not status.stdout.strip():
        print('pages unchanged; nothing to commit')
        return
    print('changed pages:\n%s' % status.stdout.strip())
    git('config', 'user.name', 'medad-publisher')
    git('config', 'user.email', 'medad-publisher@users.noreply.github.com')
    add = git('add', '--', *files)
    if add.returncode != 0:
        print('git add failed: %s' % add.stderr.strip())
        return
    commit = git('commit', '-m', message)
    if commit.returncode != 0:
        print('git commit failed: %s' % (commit.stderr or commit.stdout).strip())
        return
    push = git('push')
    print('pushed the refreshed pages' if push.returncode == 0
          else 'git push failed: %s' % push.stderr.strip())


def main(argv):
    check = '--check' in argv
    commit = '--commit' in argv or os.environ.get('GITHUB_ACTIONS') == 'true'

    # The SQL helper page is rebuilt from the file itself, with no network call,
    # so it is refreshed before anything can return early.
    import build_run_sql
    if build_run_sql.build(check=check) and commit:
        commit_pages(HELPERS, 'site: refresh the SQL helper page')

    ensure_deps()
    import build_site  # noqa: E402  (needs bs4 first)

    data = fetch()
    if data is None:
        return 0
    if not (data.get('blocks') or {}):
        print('public_content returned no blocks; pages left as they are')
        return 0

    seed = build_site.to_seed(data)
    if check:
        import cms_engine
        cms_engine.render(seed, write=False)
        print('check only: no files written')
        return 0

    import cms_engine
    cms_engine.render(seed)
    print('rendered %d blocks, %d items, %d faqs' % (
        len(seed['blocks']), len(seed['items']), len(seed['faqs'])))
    # The rendered text feeds the JSON-LD (FAQ answers, page names), so the
    # markup is rebuilt from the page as it now stands.
    import jsonld
    jsonld.main(list(PAGES))
    if commit:
        commit_pages()
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
