#!/usr/bin/env python3
"""يقترح أعلى ٣ مواضيع مؤهلة للموافقة الصباحية (بدون شبكة، بدون موديل)."""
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


def main():
    cfg = P.load_cfg()
    facts = P.load_facts()
    covered = P.areas_with_facts(facts)
    recent = P.recently_published(30)
    pending = [t for t in cfg["topics"]
               if not os.path.exists(os.path.join(ROOT, "articles", t["slug"], "index.html"))]
    rows = []
    for t in pending:
        area = t.get("area")
        area_facts = [f for f in facts if f.get("area") == area]
        dup, why = dedup.covered(t.get("title_ar") or t.get("angle") or t["slug"].replace("-", " "))
        skip_why = dedup.skip_reason(t["slug"])
        if skip_why is not None:
            why = "متخطى بقرار: %s" % (skip_why or "بدون سبب مسجّل")
        facts_ok = bool(area_facts) and t["slug"] not in recent and not dup and skip_why is None
        if area not in covered:
            continue
        score = len(area_facts) * 2
        if t["slug"] not in recent:
            score += 10
        else:
            score -= 15
        score += min(len((t.get("angle") or "").split()), 20) // 5
        if dup or skip_why is not None:
            score -= 20
        rows.append({
            "slug": t["slug"], "area": area, "angle": t.get("angle") or "",
            "facts_count": len(area_facts), "facts_ok": facts_ok, "skip": skip_why is not None,
            "skip_reason": skip_why or "",
            "published_recently": t["slug"] in recent or dup, "dup_reason": why, "score": score,
            "mark": "✅" if facts_ok else "⚠️",
        })
    rows.sort(key=lambda r: (-r["score"], r["slug"]))
    out = {"date": datetime.date.today().isoformat(), "top": rows[:3], "eligible": len(rows),
           "quota": quota.summary()}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("\n--- رسالة جاهزة ---")
    for i, r in enumerate(rows[:3], 1):
        print("%d) %s %s — %s" % (i, r["mark"], r["slug"], r["angle"]))
        print("   الدرجة: %d | وقائع: %d | %s" % (r["score"], r["facts_count"],
              r["dup_reason"] or ("اتنشر قبل كده" if r["published_recently"] else "مش منشور في آخر ٣٠ يوم")))
    if not rows:
        print("مفيش مواضيع مؤهلة — محتاج مواضيع جديدة أو وقائع لمجال تاني.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
