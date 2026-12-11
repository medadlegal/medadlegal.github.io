#!/usr/bin/env python3
"""منع التكرار: مطابقة أوسع من الـslug — كلمات مفتاحية وعنوان عربي بعد التطبيع، للمقالات والفيديوهات."""
import datetime
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

STOP = set("""من في على عن الى إلى مع هذا هذه ذلك تلك اللي اللي كل بعد قبل بين حتى لو ان أن إن ما لا مش
مش عشان علشان هو هي هم انت أنت انا أنا احنا إحنا كمان كده كدا ازاي إزاي ايه إيه فيه فيها منه منها
عليه عليها اللي واللي او أو ثم قد كان كانت يكون تكون اللي ده دي""".split())


def norm(t):
    t = t or ""
    t = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", t)   # تشكيل وتطويل
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def tokens(t):
    out = set()
    for w in norm(t).split():
        if len(w) < 3 or w in STOP:
            continue
        if w.startswith("و") and len(w) > 4:
            w = w[1:]
        out.add(w)
    return out


def _hit(a, b):
    """تطابق تقريبي بين كلمتين: واحدة جوه التانية (للجذور والصيغ)."""
    if a == b:
        return True
    if len(a) >= 4 and len(b) >= 4:
        return a in b or b in a
    return False


def shared(ta, tb):
    return {a for a in ta if any(_hit(a, b) for b in tb)}


def similarity(a, b):
    """نسبة الكلمات المشتركة لأصغر النصين — عالية يعني نفس الموضوع."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    return len(shared(ta, tb)) / min(len(ta), len(tb))


def _article_titles():
    out = []
    base = os.path.join(ROOT, "articles")
    if not os.path.isdir(base):
        return out
    for slug in os.listdir(base):
        p = os.path.join(base, slug, "index.html")
        if not os.path.isfile(p):
            continue
        try:
            html = open(p, encoding="utf-8").read(4000)
        except Exception:
            continue
        m = re.search(r"<title>(.*?)</title>", html, re.S) or re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        title = re.sub(r"<[^>]+>", " ", m.group(1)) if m else slug.replace("-", " ")
        out.append({"title": title, "slug": slug, "kind": "article", "date": ""})
    return out


def _videos():
    try:
        data = json.load(open(os.path.join(HERE, "videos.json"), encoding="utf-8"))
    except Exception:
        return []
    rows = []
    for v in data.get("videos") or []:
        rows.append({"title": v.get("title") or "", "slug": "", "kind": v.get("platform") or "video",
                     "date": v.get("date") or ""})
    return rows


def _recent(entry, days):
    d = (entry.get("date") or "").strip()
    if not d:
        return True  # مقالات على الديسك مالهاش تاريخ → نعتبرها موجودة
    try:
        return datetime.date.fromisoformat(d) >= datetime.date.today() - datetime.timedelta(days=days)
    except ValueError:
        return True


STRONG_HITS = 2  # لازم كلمتين قويتين مشتركتين على الأقل، مش كلمة واحدة


def covered(text, article_days=30, video_days=60, threshold=0.5):
    """بيرجع (True, السبب) لو النص متغطي في مقال آخر ٣٠ يوم أو فيديو آخر ٦٠ يوم.

    التغطية إما تشابه عالي (threshold+) أو كلمتين قويتين مشتركتين على الأقل.
    كلمة واحدة مشتركة مش كفاية: «العمل» أو «الحقوق» بتتكرر في مواضيع مختلفة.
    """
    head = tokens(" ".join((text or "").split()[:6]))
    strong = {w for w in head if len(w) >= 5}
    for e in _article_titles():
        sc = similarity(text, e["title"])
        hits = shared(strong, tokens(e["title"]))
        if _recent(e, article_days) and (sc >= threshold or len(hits) >= STRONG_HITS):
            return True, "مقال منشور: %s (تشابه %.2f، كلمات %d)" % (e["title"][:60], sc, len(hits))
    for e in _videos():
        sc = similarity(text, e["title"])
        hits = shared(strong, tokens(e["title"]))
        if _recent(e, video_days) and (sc >= threshold or len(hits) >= STRONG_HITS):
            return True, "فيديو %s بتاريخ %s: %s (تشابه %.2f، كلمات %d)" % (
                e["kind"], e["date"], e["title"][:60], sc, len(hits))
    return False, ""


SKIPS = os.path.join(HERE, "skips.json")


def skips(path=None):
    """المواضيع المتخطاة بقرار، من ملف قابل للتعديل. بيرجع {slug: السبب}."""
    p = path or os.environ.get("MEDAD_SKIPS") or SKIPS
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}
    rows = d.get("skips") if isinstance(d, dict) else d
    out = {}
    for r in rows or []:
        if isinstance(r, str):
            out[r] = ""
        elif isinstance(r, dict) and r.get("slug"):
            out[r["slug"]] = r.get("reason") or ""
    return out


def skip_reason(slug, path=None):
    """سبب التخطي لو الـslug متخطى، وإلا None."""
    return skips(path).get(slug)
