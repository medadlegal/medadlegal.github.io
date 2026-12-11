"""تشغيل المرحلة من سطر الأوامر.

مثال:
  cd _auto && GEMINI_API_KEY=... python3 -m longform \
    --topic "مدة الإخطار قبل إنهاء العقد" \
    --facts facts.json \
    --fact-ids labour-termination-justification-157,labour-termination-illness-173,labour-resignation-167
"""
import argparse
import json
import os
import sys

from . import config as config_mod, factsheet, render, stage


def main(argv=None):
    ap = argparse.ArgumentParser(prog="longform", description="مرحلة إنتاج الفيديو في مِداد")
    ap.add_argument("--topic", required=True, help="الموضوع اللي الفيديو بيتكلم عنه")
    ap.add_argument("--facts", default=os.path.join(config_mod.REPO, "_auto", "facts.json"))
    ap.add_argument("--fact-ids", default="", help="وقائع محددة (فاصلة بينهم). فاضي = كل المكتبة")
    ap.add_argument("--area", default="")
    ap.add_argument("--script", default="", help="سكريبت JSON جاهز بدل توليده")
    ap.add_argument("--config", default="")
    ap.add_argument("--out-root", default="")
    ap.add_argument("--slug", default="")
    ap.add_argument("--date", default="")
    ap.add_argument("--stub-tts", action="store_true",
                    help="صوت بديل للاختبار بس (نغمة) — مش للنشر")
    ap.add_argument("--skip-render", action="store_true", help="بوابات النص بس من غير رندر")
    ap.add_argument("--chunked", action="store_true",
                    help="رندر على دفعات — للفيديو الطويل (آلاف الفريمات)")
    ap.add_argument("--chunk", type=int, default=600, help="عدد الفريمات في الدفعة")
    args = ap.parse_args(argv)

    cfg = config_mod.load(args.config or None)
    sheet = factsheet.FactSheet.load(args.facts, ids=args.fact_ids.split(",") if args.fact_ids else None,
                                     area=args.area or None)
    script = None
    if args.script:
        with open(args.script, encoding="utf-8") as f:
            script = json.load(f)
    speak = None
    if args.stub_tts:
        from .narration import silent_speak as speak  # noqa: F401

    render_fn = None
    if args.chunked:
        render_fn = lambda content_path, out_path: render.run_render_chunked(  # noqa: E731
            content_path, out_path, chunk=args.chunk)
    result = stage.produce(args.topic, sheet, cfg=cfg, slug=args.slug or None, script=script,
                           speak=speak, date=args.date or None, out_root=args.out_root or None,
                           skip_render=args.skip_render, render_fn=render_fn)
    print(json.dumps({k: result.get(k) for k in ("status", "slug", "out_dir", "errors", "warnings",
                                                 "long", "short", "gemini_requests")},
                     ensure_ascii=False, indent=1))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
