#!/usr/bin/env python3
"""تشغيل تجربة كاملة لموضوع واحد لحد «جاهز للموافقة» — مفيش أي نشر.

بيستخدم نفس البرومبتات ونفس البوابات ونفس قالب الصورة المصغرة.
  GEMINI_API_KEY=... python3 _auto/sample_run.py --slug alimony-amount-egypt \
      --angle "..." --area family --out _auto/runs/alimony-sample.json
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gates  # noqa: E402
import pipeline as P  # noqa: E402
import publish  # noqa: E402


def make_thumb(art, out_png):
    """نفس قالب _cms/thumb بس بنسيب الـ PNG (render_thumb بيمسحه)."""
    tpl = open(os.path.join(P.ROOT, "_cms", "thumb", "template.html"), encoding="utf-8").read()
    esc = lambda s: (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    title = art.get("thumb_title") or art["title"]
    sub = art.get("thumb_sub") or art.get("kicker") or ""
    html = re.sub(r"<h1>.*?</h1>", "<h1>%s</h1>" % esc(title), tpl, flags=re.S)
    html = re.sub(r'<div class="sub">.*?</div>', '<div class="sub">%s</div>' % esc(sub), html, flags=re.S)
    tmp = os.path.join(P.ROOT, "_cms", "thumb", ".sample.html")
    open(tmp, "w", encoding="utf-8").write(html)
    try:
        publish.chrome_shot(tmp, out_png, 1280, 720)
    finally:
        os.remove(tmp)
    return out_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--angle", required=True)
    ap.add_argument("--area", default="family")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    cfg = P.load_cfg()
    facts = P.load_facts()
    topic = {"slug": a.slug, "area": a.area, "angle": a.angle}

    print("[1/6] كتابة المقال...", flush=True)
    art, area_facts = P.stage_article(cfg, topic, facts)
    ga = gates.check_article(art, area_facts, cfg["article"])
    print("      كلمات: %s | أخطاء البوابة: %d" % (ga["words"], len(ga["errors"])), flush=True)

    print("[2/6] المراجعة...", flush=True)
    art2, issues = P.stage_review(cfg, art, area_facts)
    ga2 = gates.check_article(art2, area_facts, cfg["article"])
    print("      ملاحظات: %d | أخطاء بعد المراجعة: %d" % (len(issues), len(ga2["errors"])), flush=True)

    print("[3/6] سكريبت الريل...", flush=True)
    script = P.stage_video(cfg, art2, area_facts)
    gv = gates.check_video(script, area_facts, cfg)
    print("      مشاهد: %d | مدة: %.1f | أخطاء: %d" % (len(script.get("beats") or []),
                                                       gv["seconds"], len(gv["errors"])), flush=True)

    print("[4/6] بيانات النشر...", flush=True)
    meta = P.stage_metadata(cfg, art2, script)
    if not (meta.get("description") or "").startswith("http"):
        meta["description"] = cfg["site"]["base_url"] + "\n\n" + (meta.get("description") or "")

    print("[5/6] الصورة المصغرة...", flush=True)
    png = os.path.join(P.ROOT, "_auto", "runs", "%s-thumb.png" % a.slug)
    os.makedirs(os.path.dirname(png), exist_ok=True)
    make_thumb(art2, png)

    out = {"topic": topic, "article": art2, "article_first_pass": art,
           "review_issues": issues, "gate_article": ga2, "gate_article_first_pass": ga,
           "script": script, "gate_video": gv, "metadata": meta, "thumb_png": png,
           "facts_used": [f["id"] for f in area_facts]}
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[6/6] اتسجل: %s" % a.out, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
