#!/usr/bin/env python3
"""خطوة لمرة واحدة: استخراج YT_REFRESH_TOKEN لحساب القناة.

بتشتغل على جهازك أو من الـ sandbox، مش في GitHub Actions.
محتاج YT_CLIENT_ID و YT_CLIENT_SECRET من Google Cloud (OAuth client من نوع Desktop).

الاستخدام:
  python3 _auto/oauth_youtube.py            # بيطبع رابط الموافقة
  python3 _auto/oauth_youtube.py --code XXX  # بيحوّل الكود لتوكن ويكتبه في ملف

التوكن بيتكتب في ~/.yt-refresh-token (مش بيطبع على الشاشة).
"""
import argparse
import json
import os
import secrets
import urllib.parse
import urllib.request

SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl"
REDIRECT = "http://localhost:8765"
TOKEN_URL = "https://oauth2.googleapis.com/token"


def env(name):
    v = (os.environ.get(name) or "").strip()
    if not v:
        raise SystemExit("محتاج %s في البيئة." % name)
    return v


def auth_url():
    q = urllib.parse.urlencode({
        "client_id": env("YT_CLIENT_ID"),
        "redirect_uri": REDIRECT,
        "response_type": "code",
        "scope": SCOPES,
        "access_type": "offline",
        "prompt": "consent",
    })
    return "https://accounts.google.com/o/oauth2/v2/auth?" + q


def exchange(code):
    body = urllib.parse.urlencode({
        "code": code.strip(),
        "client_id": env("YT_CLIENT_ID"),
        "client_secret": env("YT_CLIENT_SECRET"),
        "redirect_uri": REDIRECT,
        "grant_type": "authorization_code",
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=body,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode())
    if "refresh_token" not in data:
        raise SystemExit("مفيش refresh_token في الرد — غالبًا الكود قديم أو اتستخدم. جرّب من الأول.")
    path = os.path.expanduser("~/.yt-refresh-token")
    with open(path, "w", encoding="utf-8") as f:
        f.write(data["refresh_token"])
    os.chmod(path, 0o600)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code")
    args = ap.parse_args()
    if args.code:
        path = exchange(args.code)
        print("تم. التوكن اتكتب في %s (الطول %d حرف). ضيفه في GitHub Secrets باسم YT_REFRESH_TOKEN."
              % (path, len(open(path).read())))
    else:
        print(auth_url())


if __name__ == "__main__":
    main()
