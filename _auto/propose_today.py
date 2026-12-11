#!/usr/bin/env python3
"""يقترح أعلى ٣ مواضيع مؤهلة للموافقة الصباحية (بدون شبكة، بدون موديل).

«مؤهل» هنا معناه قابل للشغل فعلًا: نفس بوابة الوقائع بتتشغّل على عنوان الموضوع،
فمفيش موضوع بيتعرض كاقتراح وهو هيتوقف عند بوابة الوقائع.
"""
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import pipeline as P  # noqa: E402
import quota  # noqa: E402
import dedup  # noqa: E402
from discovery import facts_gate  # noqa: E402


def build(cfg, facts, recent, root=ROOT, today=None):
    """بيرجع dict فيه top (المؤهل فعلًا) وblocked (اللي هيتوقف وسببه)."""
    covered = P.areas_with_facts(facts)
    today = today or datetime.date.today()
    rows = []
    for t in cfg["topics"]:
        if os.path.exists(os.path.join(root, "articles", t["slug"], "index.html")):
            continue
        area = t.get("area")
        if area not in covered:
            continue
        text = t.get("title_ar") or t.get("angle") or t["slug"].replace("-", " ")
        ok_facts, matched, facts_why = facts_gate.find_facts(text, area, facts, today=today)
        dup, why = dedup.covered(text)
        skip_why = dedup.skip_reason(t["slug"])
        reasons = []
        if not ok_facts:
            reasons.append(facts_why or "مفيش وقائع مطابقة للموضوع")
        if dup:
            reasons.append(why)
        if skip_why is not None:
            reasons.append("متخطى بقرار: %s" % (skip_why or "بدون سبب مسجّل"))
        if t["slug"] in recent:
            reasons.append("اتنشر في آخر ٣٠ يوم")
        facts_ok = not reasons
        score = len(matched) * 2
        if t["slug"] not in recent:
            score += 10
        else:
            score -= 15
        score += min(len((t.get("angle") or "").split()), 20) // 5
        if not facts_ok:
            score -= 20
        rows.append({
            "slug": t["slug"], "area": area, "angle": t.get("angle") or "",
            "facts_count": len(matched), "facts_ok": facts_ok,
            "skip": skip_why is not None, "skip_reason": skip_why or "",
            "published_recently": t["slug"] in recent or dup,
            "dup_reason": "؛ ".join(reasons), "score": score,
            "mark": "✅" if facts_ok else "⚠️",
        })
    rows.sort(key=lambda r: (-r["score"], r["slug"]))
    eligible = [r for r in rows if r["facts_ok"]]
    blocked = [r for r in rows if not r["facts_ok"]]
    return {"date": today.isoformat(), "top": eligible[:3], "eligible": len(eligible),
            "blocked": blocked, "quota": quota.summary()}


def main():
    cfg = P.load_cfg()
    facts = P.load_facts()
    recent = P.recently_published(30)
    out = build(cfg, facts, recent)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("\n--- رسالة جاهزة ---")
    if not out["top"]:
        print("مفيش مواضيع مؤهلة — كل المواضيع المتاحة هتتوقف عند بوابة الوقائع أو منع التكرار. محتاج وقائع جديدة أو موضوع جديد.")
    for i, r in enumerate(out["top"], 1):
        print("%d) %s %s — %s" % (i, r["mark"], r["slug"], r["angle"]))
        print("   الدرجة: %d | وقائع مطابقة: %d | جاهز للنشر" % (r["score"], r["facts_count"]))
    if out["blocked"]:
        print("\n--- مش هيتعرض كاقتراح (هيتوقف عند البوابة) ---")
        for r in out["blocked"]:
            print("- %s: %s" % (r["slug"], r["dup_reason"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
