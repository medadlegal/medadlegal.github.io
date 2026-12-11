"""المرحلة كاملة: موضوع + ورقة وقائع ← فيديو طويل ← بوابات ← Short مشتق ← مخرجات.

الترتيب إلزامي: مفيش Short قبل ما الطويل يعدي كل الفحوص. ولو الطويل نجح والـShort
فشل، الطويل بينشر والـShort يتأجل للمحاولة الجاية.
"""
import datetime
import json
import os

from . import arabic_review, audiogate, captions, config as config_mod, covers, gates, metadata, narration as narration_mod, spelling
from . import render, script_gen, videogate

KIND_DIR = "out"


def _today():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).date().isoformat()


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return path


def _srt_beats(script, narration, picks=None):
    """نصوص الترجمة بتوقيت البيوت. picks: بيوت مختارة (الـShort) أو كل البيوت."""
    keys = {(p["section"], p["index"]) for p in picks} if picks else None
    rows, cursor = [], 0.0
    for beat in narration["beats"]:
        if keys is not None and (beat["section"], beat["index"]) not in keys:
            continue
        rows.append({"text": gates.spoken(beat["text"]), "start": cursor, "duration": beat["duration"]})
        cursor += beat["duration"]
    return rows


def produce(topic, sheet, cfg=None, slug=None, script=None, speak=None, generate_json=None,
            date=None, out_root=None, quota_remaining=None, skip_render=False, render_fn=None):
    """بيرجع dict فيه ok، المسارات، وتقرير كل بوابة. مبيرميش استثناء للفشل العادي."""
    cfg = cfg or config_mod.load()
    render_fn = render_fn or render.run_render
    date = date or _today()
    result = {"topic": topic, "date": date, "status": "failed", "errors": [], "warnings": []}

    # ١. السكريبت
    if script is None:
        script = script_gen.generate(topic, sheet, cfg, generate_json=generate_json)
    script = spelling.fix_script(script)
    script_gen.validate(script)
    slug = slug or script.get("slug") or "video"
    out_dir = os.path.join(out_root or os.path.join(config_mod.REPO, KIND_DIR), "%s-%s" % (date, slug))
    content_dir = os.path.join(config_mod.video_dir(), cfg["paths"]["content_dir"])
    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, "script.json"), script)
    result.update({"slug": slug, "out_dir": out_dir, "as_of": sheet.as_of()})

    # ٢. بوابات السكريبت — قبل أي صوت أو رندر
    script_gate = gates.run_script_gates(script, sheet, cfg)
    script_gate["errors"].extend(gates.check_blocklist(script, config_mod.blocklist(cfg))[0])
    script_gate["ok"] = not script_gate["errors"]
    result["gates"] = {"script": script_gate}
    if not script_gate["ok"]:
        result["errors"].extend(script_gate["errors"])
        result["status"] = "failed"
        _write_json(os.path.join(out_dir, "report.json"), result)
        return result

    # ٢.٥ المراجعة العربية (نحو وإعراب ومعاجم) — قبل أي TTS، وأي ملاحظة مفتوحة بتوقف المرحلة
    if (cfg.get("arabic_review") or {}).get("enabled", True):
        try:
            review = arabic_review.review(script, cfg, generate_json)
        except arabic_review.ReviewUnavailable as exc:
            result["status"] = "deferred"
            result["errors"].append("المراجعة العربية مش قادرة تشتغل — مفيش صوت من غيرها: %s" % exc)
            _write_json(os.path.join(out_dir, "report.json"), result)
            return result
        script, notes = arabic_review.apply_fixes(script, review["notes"])
        _write_json(os.path.join(out_dir, "arabic-review.json"),
                    {"checked": review["checked"], "notes": notes})
        ar_errors, ar_checks = arabic_review.check(notes, cfg)
        result["gates"]["arabic_review"] = {"ok": not ar_errors, "errors": ar_errors,
                                            "checks": ar_checks}
        if ar_errors:
            result["errors"].extend(ar_errors)
            result["status"] = "failed"
            _write_json(os.path.join(out_dir, "report.json"), result)
            return result

    # ٣. الصوت
    try:
        narr = narration_mod.narrate(script, cfg, os.path.join(config_mod.video_dir(),
                                                              cfg["paths"]["voice_dir"], slug),
                                     speak=speak, quota_remaining=quota_remaining)
    except narration_mod.Deferred as exc:
        result["status"] = "deferred"
        result["errors"].append(str(exc))
        _write_json(os.path.join(out_dir, "report.json"), result)
        return result
    result["gemini_requests"] = narr["requests"]
    audio_gate = audiogate.check_sections(narr["sections"], cfg)
    result["gates"]["audio_long"] = audio_gate
    if not audio_gate["ok"]:
        result["errors"].extend(audio_gate["errors"])
        result["status"] = "failed"
        _write_json(os.path.join(out_dir, "report.json"), result)
        return result

    # ٤. الفيديو الطويل
    long_content = render.build_content(script, narr, cfg, kind="long")
    long_content_path = render.write_content(long_content, os.path.join(content_dir, "%s-16x9.json" % slug))
    long_mp4 = os.path.join(out_dir, "long_16x9.mp4")
    if not skip_render:
        render_fn(long_content_path, long_mp4)
    expected = render.expected_seconds(long_content)
    long_gate = videogate.check_file(long_mp4, "long", cfg, expected_seconds=expected,
                                              content=long_content)
    max_chars = cfg["gates"].get("max_caption_chars", 95)
    long_srt = captions.build(_srt_beats(script, narr), os.path.join(out_dir, "long_16x9.srt"), max_chars=max_chars)
    srt_errors, srt_checks = captions.check(long_srt, len(_srt_beats(script, narr)), cfg)
    long_gate["errors"].extend(srt_errors)
    long_gate["checks"].update(srt_checks)
    long_gate["ok"] = not long_gate["errors"]
    result["gates"]["long"] = long_gate
    result["long"] = {"file": long_mp4, "srt": long_srt,
                      "duration": videogate.duration(long_mp4) if os.path.exists(long_mp4) else None}
    if not long_gate["ok"]:
        result["errors"].extend(long_gate["errors"])
        result["status"] = "failed"
        _write_json(os.path.join(out_dir, "report.json"), result)
        return result

    # ٥. الـShort المستقل: سكريبت من الوقائع + تعليق صوتي خاص + رندر عمودي من الصفر
    short_script = script_gen.generate(topic, sheet, cfg, generate_json=generate_json, kind="short")
    short_script = script_gen.normalize_short(short_script, sheet, cfg)
    short_script = spelling.fix_script(short_script)
    short_script_gate = gates.run_script_gates(short_script, sheet, cfg, kind="short")
    short_script_gate["errors"].extend(gates.check_blocklist(short_script, config_mod.blocklist(cfg))[0])
    short_script_gate["ok"] = not short_script_gate["errors"]
    result["gates"]["short_script"] = short_script_gate
    if not short_script_gate["ok"]:
        result["errors"].extend(short_script_gate["errors"])
        result["status"] = "long_ok_short_failed"
        _write_json(os.path.join(out_dir, "report.json"), result)
        return result

    # ٥.١ المراجعة العربية للـShort كمان — قبل أي TTS بتاعه
    if (cfg.get("arabic_review") or {}).get("enabled", True):
        try:
            short_review = arabic_review.review(short_script, cfg, generate_json)
        except arabic_review.ReviewUnavailable as exc:
            result["status"] = "long_ok_short_deferred"
            result["errors"].append("المراجعة العربية للـShort مش قادرة تشتغل: %s" % exc)
            _write_json(os.path.join(out_dir, "report.json"), result)
            return result
        short_script, short_notes = arabic_review.apply_fixes(short_script, short_review["notes"])
        _write_json(os.path.join(out_dir, "arabic-review-short.json"),
                    {"checked": short_review["checked"], "notes": short_notes})
        ar_short_errors, ar_short_checks = arabic_review.check(short_notes, cfg)
        result["gates"]["short_arabic_review"] = {"ok": not ar_short_errors,
                                                  "errors": ar_short_errors,
                                                  "checks": ar_short_checks}
        if ar_short_errors:
            result["errors"].extend(ar_short_errors)
            result["status"] = "long_ok_short_failed"
            _write_json(os.path.join(out_dir, "report.json"), result)
            return result

    _write_json(os.path.join(out_dir, "short_script.json"), short_script)

    try:
        short_narr = narration_mod.narrate(
            short_script, cfg,
            os.path.join(config_mod.video_dir(), cfg["paths"]["voice_dir"], "%s-short" % slug),
            speak=speak, quota_remaining=quota_remaining)
    except narration_mod.Deferred as exc:
        result["status"] = "long_ok_short_deferred"
        result["errors"].append(str(exc))
        _write_json(os.path.join(out_dir, "report.json"), result)
        return result
    result["gemini_requests"] = narr["requests"] + short_narr["requests"]
    audio_gate_short = audiogate.check_sections(short_narr["sections"], cfg)
    result["gates"]["audio_short"] = audio_gate_short
    if not audio_gate_short["ok"]:
        result["errors"].extend(audio_gate_short["errors"])
        result["status"] = "long_ok_short_failed"
        _write_json(os.path.join(out_dir, "report.json"), result)
        return result

    short_content = render.build_content(short_script, short_narr, cfg, kind="short")
    short_content_path = render.write_content(short_content, os.path.join(content_dir, "%s-9x16.json" % slug))
    short_mp4 = os.path.join(out_dir, "short_9x16.mp4")
    if not skip_render:
        render_fn(short_content_path, short_mp4)
    short_expected = render.expected_seconds(short_content)
    short_gate = videogate.check_file(short_mp4, "short", cfg, expected_seconds=short_expected,
                                              content=short_content)
    short_beats = _srt_beats(short_script, short_narr)
    short_srt = captions.build(short_beats, os.path.join(out_dir, "short_9x16.srt"), max_chars=max_chars)
    srt_errors, srt_checks = captions.check(short_srt, len(short_beats), cfg)
    short_gate["errors"].extend(srt_errors)
    short_gate["checks"].update(srt_checks)
    short_gate["ok"] = not short_gate["errors"]
    result["gates"]["short"] = short_gate
    result["short"] = {"file": short_mp4, "srt": short_srt,
                       "script": os.path.join(out_dir, "short_script.json"),
                       "duration": videogate.duration(short_mp4) if os.path.exists(short_mp4) else None}
    if not short_gate["ok"]:
        result["errors"].extend(short_gate["errors"])
        result["status"] = "long_ok_short_failed"
        _write_json(os.path.join(out_dir, "report.json"), result)
        return result

    # ٦. الكفرات والميتاداتا والمانيفست
    made = covers.make(script, cfg, out_dir, content_dir)
    result.update(made)
    meta = metadata.build(script, sheet, cfg, sheet.as_of())
    _write_json(os.path.join(out_dir, "metadata.json"), meta)
    manifest = {
        "slug": slug, "topic": topic, "date": date, "as_of": sheet.as_of(),
        "fact_ids": sheet.ids, "fact_status": sheet.statuses(),
        "excluded_facts": sheet.excluded,
        "sections": [{"id": s["id"], "kind": s["kind"], "beats": len(s.get("beats") or []),
                      "fact_ids": s.get("fact_ids") or [],
                      "seconds": {x["id"]: x["duration"] for x in narr["sections"]}.get(s["id"])}
                     for s in script["sections"]],
        "short_sections": [{"id": s["id"], "kind": s["kind"], "beats": len(s.get("beats") or []),
                            "fact_ids": s.get("fact_ids") or [],
                            "seconds": {x["id"]: x["duration"] for x in short_narr["sections"]}.get(s["id"])}
                           for s in short_script["sections"]],
        "assets": {"voice": [s["file"] for s in narr["sections"]],
                   "music": cfg["audio"]["music"], "logo": "assets/medad-logo.svg"},
        "content": {"long": long_content_path, "short": short_content_path},
        "outputs": {"long": long_mp4, "short": short_mp4},
    }
    _write_json(os.path.join(out_dir, "manifest.json"), manifest)

    result["status"] = "ok"
    result["metadata"] = meta
    _write_json(os.path.join(out_dir, "report.json"), result)
    return result
