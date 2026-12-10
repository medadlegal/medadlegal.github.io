#!/usr/bin/env python3
"""تشغيل تجربة موضوع واحد على مراحل (كل مرحلة نداء واحد للموديل)، مع حفظ الحالة.

  GEMINI_API_KEY=... python3 _auto/sample_stage.py --state _auto/runs/alimony-state.json --stage article
  ... --stage review | script | meta | thumb | report

مفيش نشر ولا كتابة على الموقع. الصورة المصغرة بتتحفظ PNG.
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

TOPIC = {"slug": "alimony-amount-egypt", "area": "family",
         "angle": "النفقة كام ومين بيدفعها ومتى بتتغير: تقدير النفقة، ونفقة الأولاد، وإيه اللي بيحصل لو الزوج امتنع"}


def load(path):
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return {"topic": TOPIC}


def save(path, st):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(st, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def make_thumb(art, out_png):
    tpl = open(os.path.join(P.ROOT, "_cms", "thumb", "template.html"), encoding="utf-8").read()
    esc = lambda s: (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    html = re.sub(r"<h1>.*?</h1>", "<h1>%s</h1>" % esc(art.get("thumb_title") or art["title"]),
                  tpl, flags=re.S)
    html = re.sub(r'<div class="sub">.*?</div>',
                  '<div class="sub">%s</div>' % esc(art.get("thumb_sub") or art.get("kicker") or ""),
                  html, flags=re.S)
    tmp = os.path.join(P.ROOT, "_cms", "thumb", ".sample.html")
    open(tmp, "w", encoding="utf-8").write(html)
    try:
        publish.chrome_shot(tmp, out_png, 1280, 720)
    finally:
        os.remove(tmp)
    return out_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--stage", required=True)
    a = ap.parse_args()
    st = load(a.state)
    cfg = P.load_cfg()
    facts = P.load_facts()

    if a.stage == "article":
        art, area_facts = P.stage_article(cfg, st["topic"], facts)
        ga = gates.check_article(art, area_facts, cfg["article"])
        st["article_first_pass"] = art
        st["gate_first_pass"] = ga
        st["facts_pool"] = [f["id"] for f in area_facts]
        save(a.state, st)
        print("كلمات: %s | أخطاء: %d" % (ga["words"], len(ga["errors"])))
        for e in ga["errors"]:
            print("  ✗", e)
        for w in ga["warnings"]:
            print("  !", w)
        print("العنوان:", art.get("title"))

    elif a.stage == "review":
        pool = [f for f in facts if f["id"] in set(st["facts_pool"])]
        art2, issues = P.stage_review(cfg, st["article_first_pass"], pool)
        ga2 = gates.check_article(art2, pool, cfg["article"])
        st["article"] = art2
        st["review_issues"] = issues
        st["gate"] = ga2
        save(a.state, st)
        print("ملاحظات المراجعة: %d | أخطاء بعد المراجعة: %d" % (len(issues), len(ga2["errors"])))
        for i in issues:
            print("  -", i)
        for e in ga2["errors"]:
            print("  ✗", e)

    elif a.stage == "repair":
        pool = [f for f in facts if f["id"] in set(st["facts_pool"])]
        errs = st["gate"]["errors"] + st["gate_video"]["errors"] if st.get("gate_video") else st["gate"]["errors"]
        p = P.fill(P.prompt("06-repair.md"), FACTS=P.facts_block(pool),
                   ERRORS="\n".join("- %s" % e for e in errs),
                   ARTICLE=json.dumps(st["article"], ensure_ascii=False, indent=1)[:20000])
        out = P.llm.generate_json(p, cfg["models"]["text"], temperature=0.2)
        art3 = out.get("article") or st["article"]
        art3.setdefault("slug", st["article"]["slug"])
        ga3 = gates.check_article(art3, pool, cfg["article"])
        st["article"] = art3
        st["gate"] = ga3
        st["repair_note"] = out.get("what_changed")
        save(a.state, st)
        print("التصليح:", out.get("what_changed"))
        print("أخطاء بعد التصليح: %d" % len(ga3["errors"]))
        for e in ga3["errors"]:
            print("  ✗", e)

    elif a.stage == "script":
        pool = [f for f in facts if f["id"] in set(st["facts_pool"])]
        script = P.stage_video(cfg, st["article"], pool)
        gv = gates.check_video(script, pool, cfg)
        st["script"] = script
        st["gate_video"] = gv
        save(a.state, st)
        print("مشاهد: %d | مدة: %.1f ثانية | أخطاء: %d" %
              (len(script.get("beats") or []), gv["seconds"], len(gv["errors"])))
        for e in gv["errors"]:
            print("  ✗", e)

    elif a.stage == "meta":
        meta = P.stage_metadata(cfg, st["article"], st["script"])
        if not (meta.get("description") or "").startswith("http"):
            meta["description"] = cfg["site"]["base_url"] + "\n\n" + (meta.get("description") or "")
        st["meta"] = meta
        save(a.state, st)
        print("العنوان:", meta.get("title"))

    elif a.stage == "tiktok":
        p = P.fill(P.prompt("07-tiktok.md"),
                   VIDEO=json.dumps({"beats": st["script"].get("beats"), "thumb": st["script"].get("thumb")},
                                    ensure_ascii=False)[:8000])
        out = P.llm.generate_json(p, cfg["models"]["text"], temperature=0.6)
        st["tiktok"] = out
        save(a.state, st)
        print("كابشن تيك توك جاهز")

    elif a.stage == "thumb":
        png = os.path.join(P.ROOT, "_auto", "runs", "%s-thumb.png" % st["topic"]["slug"])
        make_thumb(st["article"], png)
        st["thumb_png"] = png
        save(a.state, st)
        print("الصورة:", png)

    else:
        raise SystemExit("مرحلة غير معروفة: %s" % a.stage)
    return 0


if __name__ == "__main__":
    sys.exit(main())
