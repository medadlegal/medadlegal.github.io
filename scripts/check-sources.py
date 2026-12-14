#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فاحص مصادر مركز البحث.

بيفتح كل رابط في research/sources.json ويسجل نتيجة حقيقية:
كود HTTP، الرابط النهائي بعد التحويل، عنوان الصفحة، وتاريخ الفحص.

    python3 scripts/check-sources.py              # يفحص ويسجل في الملف
    python3 scripts/check-sources.py --dry-run    # يعرض النتيجة من غير ما يكتب
    python3 scripts/check-sources.py --only eg-cc

الحالات:
    ok            الرابط رد بصفحة (2xx)
    blocked       الموقع رفض الوصول الآلي (401/403/429/451/999 أو صفحة حماية)
    notfound      الصفحة مش موجودة (404/410)
    error         خطأ من السيرفر (5xx)
    timeout       مفيش رد في الوقت المحدد
    unreachable   تعذر الاتصال (DNS/شبكة/شهادة)

الفحص بيثبت إن الصفحة موجودة وبتفتح — مش إن كل محتواها صحيح.
مفيش هنا أي محاولة لتجاوز CAPTCHA أو تسجيل دخول أو حماية.
"""
import argparse, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "research", "sources.json")

UA = ("Mozilla/5.0 (compatible; MedadSourceCheck/1.0; "
      "+https://medadlegal.github.io/research/)")
TIMEOUT = 25

BLOCK_CODES = {401, 402, 403, 407, 429, 451, 999}


def fetch(url):
    import requests
    t0 = time.time()
    try:
        r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "ar,en;q=0.8"},
                         timeout=TIMEOUT, allow_redirects=True)
    except requests.exceptions.SSLError:
        # الشهادة فيها مشكلة، بس الموقع ممكن يفتح. بنحاول تاني من غير تحقق الشهادة،
        # ونسجل التحذير بدل ما نخفي المصدر.
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "ar,en;q=0.8"},
                             timeout=TIMEOUT, allow_redirects=True, verify=False)
            res = _classify(r, t0)
            res["note"] = "شهادة TLS غير صالحة — بيفتح في المتصفح مع تحذير"
            res["tls"] = "invalid"
            return res
        except Exception:
            return {"status": "unreachable", "http": None, "note": "شهادة TLS غير صالحة ومفيش اتصال"}
    except requests.exceptions.Timeout:
        return {"status": "timeout", "http": None, "note": "مفيش رد في %d ثانية" % TIMEOUT}
    except requests.exceptions.RequestException as e:
        kind = type(e).__name__
        return {"status": "unreachable", "http": None, "note": kind}
    return _classify(r, t0)


BOT_TITLES = ("just a moment", "attention required", "client challenge",
              "access denied", "request rejected", "are you a robot",
              "pardon our interruption", "ddos protection", "captcha")


def _classify(r, t0):
    import re
    ms = int((time.time() - t0) * 1000)
    code = r.status_code
    title = None
    try:
        m = re.search(r"<title[^>]*>(.*?)</title>", r.text[:200000], re.S | re.I)
        if m:
            title = re.sub(r"\s+", " ", m.group(1)).strip()[:160]
    except Exception:
        pass
    low = (title or "").lower()
    if 200 <= code < 300 and any(b in low for b in BOT_TITLES):
        status = "blocked"      # صفحة حماية بدل المحتوى
    elif 200 <= code < 300:
        status = "ok"
    elif code in BLOCK_CODES:
        status = "blocked"
    elif code in (404, 410):
        status = "notfound"
    elif 300 <= code < 400:
        status = "ok"  # التحويلات بتتتبع، الحالة دي نادرة
    else:
        status = "error"
    return {"status": status, "http": code, "final_url": r.url, "title": title, "ms": ms}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", action="append", default=None)
    args = ap.parse_args()

    doc = json.load(open(SRC, encoding="utf-8"))
    items = [s for s in doc["sources"] if s.get("url")]
    if args.only:
        items = [s for s in items if s["id"] in args.only]
    if not items:
        print("مفيش مصادر بروابط")
        return 0

    print("بيفحص %d مصدر…" % len(items))
    with ThreadPoolExecutor(max_workers=12) as ex:
        results = list(ex.map(lambda s: (s["id"], fetch(s["url"])), items))

    by_id = dict(results)
    now = datetime.now(timezone.utc).astimezone().replace(microsecond=0)
    counts = {}
    for s in doc["sources"]:
        res = by_id.get(s["id"])
        if not res:
            continue
        chk = s.setdefault("check", {})
        chk.update({"status": res["status"], "http": res.get("http"),
                    "at": now.isoformat(), "final_url": res.get("final_url"),
                    "title": res.get("title"), "note": res.get("note")})
        # إمكانية البحث الآلي: الحجب معناه إن الفحص الآلي مش ممكن، والزر اليدوي هو البديل
        if res["status"] in ("blocked", "timeout", "unreachable") and s.get("search_mode") == "direct":
            s["search_mode"] = "manual"
        counts[res["status"]] = counts.get(res["status"], 0) + 1

    for s in doc["sources"]:
        c = s.get("check") or {}
        if c.get("status") and c["status"] != "unchecked":
            print("  %-14s %-3s %s — %s" % (c["status"], c.get("http") or "-", s["id"], s["name"]))
    print("\nالملخص:", ", ".join("%s=%d" % kv for kv in sorted(counts.items())))

    if not args.dry_run:
        doc["updated"] = now.isoformat()
        json.dump(doc, open(SRC, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("اتكتب في", SRC)
    return 0


if __name__ == "__main__":
    sys.exit(main())
