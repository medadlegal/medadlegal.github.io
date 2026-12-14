#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فاحص مصادر مركز البحث.

بيفتح كل رابط في research/sources.json ويسجل نتيجة حقيقية:
كود HTTP، الرابط النهائي بعد التحويل، عنوان الصفحة، وتاريخ الفحص.

    python3 scripts/check-sources.py              # يفحص ويسجل في الملف
    python3 scripts/check-sources.py --dry-run    # يعرض النتيجة من غير ما يكتب
    python3 scripts/check-sources.py --only eg-cc

الحالات (كل حالة مستقلة وواضحة):
    ok            الرابط رد بصفحة (2xx)
    blocked       الموقع رفض الوصول الآلي (401/403/451/999 أو صفحة حماية)
    ratelimit     الموقع حدّد الطلبات (429) — مش دليل إن المصدر متاح ولا متوقف
    notfound      الصفحة مش موجودة (404/410)
    server_error  خطأ من السيرفر (5xx)
    tls           فشل شهادة TLS — مفيش إعادة محاولة بدون تحقق الشهادة
    timeout       مفيش رد في الوقت المحدد
    network       تعذر الاتصال (DNS/شبكة/وجهة غير عامة)
    unchecked     ما اتفحصش

قواعد ملزمة:
- الفحص بيستهدف وجهات عامة (http/https بس، ومن غير عناوين داخلية أو محلية).
- مفيش أي محاولة لتجاوز CAPTCHA أو تسجيل دخول أو حماية، ومفيش تعطيل للتحقق من الشهادة.
- الفحص بيثبت إن الصفحة موجودة — مش إن كل محتواها صحيح.
- الفشل المؤقت (timeout/network/ratelimit/server_error) مش بيغيّر تصنيف المصدر ولا إعداد البحث فيه.
"""
import argparse, ipaddress, json, os, re, socket, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "research", "sources.json")

UA = ("Mozilla/5.0 (compatible; MedadSourceCheck/1.0; "
      "+https://medadlegal.github.io/research/)")
TIMEOUT = 25
MAX_REDIRECTS = 5
BLOCK_CODES = {401, 402, 403, 407, 451, 999}
BOT_TITLES = ("just a moment", "attention required", "client challenge",
              "access denied", "request rejected", "are you a robot",
              "pardon our interruption", "ddos protection", "captcha")


def _addr_ok(ip_str):
    """العنوان لازم يكون public unicast مخصص لاتصال مباشر.
    بنستبعد كل فئة صريح — مش معتمدين على is_global لوحده."""
    try:
        a = ipaddress.ip_address(ip_str)
    except ValueError:
        return False, "عنوان غير صالح"
    checks = [
        (a.is_multicast, "multicast"),
        (a.is_loopback, "loopback"),
        (a.is_link_local, "link-local"),
        (a.is_private, "private / shared (CGNAT)"),
        (a.is_reserved, "reserved"),
        (a.is_unspecified, "unspecified"),
        (getattr(a, "is_site_local", False), "site-local"),
        (not getattr(a, "is_unicast", True), "مش unicast"),
        (not a.is_global, "مش public"),
    ]
    for bad, why in checks:
        if bad:
            return False, why
    return True, ""


def public_target(url):
    """الوجهة لازم تكون http(s) وكل عنوان بيرجع من تحليلها public unicast.
    أي فشل في التحليل = رفض (fail closed) — مفيش طلب بيتبعت لوجهة مش متحقق منها."""
    try:
        u = urlparse(url)
    except Exception:
        return False, "رابط غير صالح"
    if u.scheme not in ("http", "https"):
        return False, "بروتوكول غير مدعوم"
    host = (u.hostname or "").lower().rstrip(".")
    if not host:
        return False, "مفيش اسم نطاق"
    if host == "localhost" or host.endswith(".local") or host.endswith(".internal"):
        return False, "وجهة محلية"
    try:
        infos = socket.getaddrinfo(host, None)
    except Exception:
        return False, "فشل تحليل DNS"          # fail closed
    if not infos:
        return False, "تحليل DNS رجع فاضي"      # fail closed
    for info in infos:
        ok, why = _addr_ok(info[4][0])
        if not ok:
            return False, why
    return True, ""


def classify(code, title):
    low = (title or "").lower()
    if 200 <= code < 300:
        if any(b in low for b in BOT_TITLES):
            return "blocked"
        return "ok"
    if code in BLOCK_CODES:
        return "blocked"
    if code == 429:
        return "ratelimit"
    if code in (404, 410):
        return "notfound"
    if 300 <= code < 400:
        return "ok"
    if 500 <= code < 600:
        return "server_error"
    return "server_error"


def fetch(url):
    """بيفتح الرابط بيدوي: كل تحويل بيتحقق منه **قبل** ما الطلب يتبعت للوجهة الجديدة."""
    import requests
    from urllib.parse import urljoin

    t0 = time.time()
    current = url
    hops = 0
    while True:
        allowed, why = public_target(current)
        if not allowed:
            return {"status": "network", "http": None,
                    "note": "وجهة مرفوضة قبل الطلب: %s" % why}
        try:
            r = requests.get(current, headers={"User-Agent": UA, "Accept-Language": "ar,en;q=0.8"},
                             timeout=TIMEOUT, allow_redirects=False)
        except requests.exceptions.SSLError:
            return {"status": "tls", "http": None,
                    "note": "فشل التحقق من شهادة TLS — الموقع ما اتفحصش آليًا"}
        except requests.exceptions.TooManyRedirects:
            return {"status": "network", "http": None, "note": "تحويلات أكتر من الحد"}
        except requests.exceptions.Timeout:
            return {"status": "timeout", "http": None, "note": "مفيش رد في %d ثانية" % TIMEOUT}
        except requests.exceptions.RequestException as e:
            return {"status": "network", "http": None, "note": type(e).__name__}
        if 300 <= r.status_code < 400 and r.headers.get("Location"):
            hops += 1
            if hops > MAX_REDIRECTS:
                return {"status": "network", "http": r.status_code,
                        "note": "تحويلات أكتر من %d" % MAX_REDIRECTS}
            current = urljoin(current, r.headers["Location"])
            continue
        break

    code = r.status_code
    title = None
    try:
        m = re.search(r"<title[^>]*>(.*?)</title>", r.text[:200000], re.S | re.I)
        if m:
            title = re.sub(r"\s+", " ", m.group(1)).strip()[:160]
    except Exception:
        pass
    status = classify(code, title)
    final = current
    host_in = (urlparse(url).hostname or "").lower()
    host_out = (urlparse(final).hostname or "").lower()
    return {"status": status, "http": code, "final_url": final, "title": title,
            "ms": int((time.time() - t0) * 1000),
            "redirected": host_in != host_out,
            "hops": hops, "note": None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", action="append", default=None)
    ap.add_argument("--out", default=None, help="مسار ملف النتيجة (افتراضي: نفس sources.json)")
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
                    "title": res.get("title"), "note": res.get("note"),
                    "redirected": res.get("redirected", False)})
        counts[res["status"]] = counts.get(res["status"], 0) + 1

    for s in doc["sources"]:
        c = s.get("check") or {}
        if c.get("status") and c.get("status") != "unchecked":
            print("  %-13s %-4s %s — %s" % (c["status"], c.get("http") or "-", s["id"], s["name"]))
    # ملخصين منفصلين — عشان مفيش رقم يتقرا كإنه إجمالي وهو لمجموعة تانية
    import collections
    by_status = lambda rows: collections.Counter(
        (x.get("check") or {}).get("status") or "unchecked" for x in rows)
    pending = [x for x in doc["sources"] if x.get("review") == "pending"]
    visible = [x for x in doc["sources"] if x.get("review") != "pending"]
    for label, rows in (("الظاهرة في المركز", visible), ("كل القاعدة", doc["sources"])):
        c = by_status(rows)
        print("\n%s: %d مصدر — %s = %d" % (
            label, len(rows), ", ".join("%s=%d" % kv for kv in sorted(c.items())), sum(c.values())))
    print("(منهم %d بانتظار المراجعة: %s)" % (
        len(pending), ", ".join("%s=%d" % kv for kv in sorted(by_status(pending).items()))))

    if not args.dry_run:
        doc["updated"] = now.isoformat()
        out = args.out or SRC
        tmp = out + ".tmp"
        json.dump(doc, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, out)   # الكتابة الذرية: أي فشل بيسيب الملف القديم زي ما هو
        print("اتكتب في", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
