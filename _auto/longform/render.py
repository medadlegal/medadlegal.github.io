"""بناء ملف محتوى الرندر (قالب _video الرسمي) وتشغيل render.mjs."""
import json
import os
import re
import subprocess

from . import config as config_mod


MUSIC_DEFAULT = object()


def _audio_block(cfg, music=MUSIC_DEFAULT):
    """music: None معناها الفيديو ده من غير موسيقى، ومسار معناها بيد تاني،
    وMUSIC_DEFAULT معناها الافتراضي من video_config.json."""
    a = cfg["audio"]
    bed = a["music"] if music is MUSIC_DEFAULT else music
    return {"music": bed, "tail": a["tail"], "underVoiceDb": a["underVoiceDb"],
            "duckDb": a["duckDb"], "targetLufs": a["targetLufs"], "truePeak": a["truePeak"],
            "levelLines": a["levelLines"]}


def _end_block(cfg, short=False):
    e = cfg["end_card"]
    lines = ["واتساب: %s" % e["whatsapp"], e["site"]]
    block = {"duration": cfg["short"]["end_card_seconds"] if short else cfg["long"]["end_card_seconds"],
             "staticHold": 1.0, "tagline": e["tagline"], "button": e["button"],
             "name": e["name"], "lines": lines, "disclaimer": e["disclaimer"]}
    return block


def _section_first_index(narration, sid):
    for i, beat in enumerate(narration["beats"]):
        if beat["section"] == sid:
            return i
    raise SystemExit("مفيش بيوت للقسم %s" % sid)


def _rel(path):
    """مسار نسبي لمجلد _video — render.mjs بيقرا منه."""
    video_dir = config_mod.video_dir()
    return os.path.relpath(path, video_dir)


def _music_for(script):
    """مفتاح إطفاء الموسيقى لكل فيديو: audio.music = null في السكريبت يخلي الفيديو ده من غير موسيقى."""
    block = script.get("audio") if isinstance(script, dict) else None
    if isinstance(block, dict) and "music" in block:
        return block["music"]
    return MUSIC_DEFAULT


def build_content(script, narration, cfg, kind="long", beat_picks=None):
    """kind: long (16:9) أو short (9:16). beat_picks: بيوت الـShort (قائمة {section,index})."""
    if kind == "long":
        spec, width, height = cfg["long"], cfg["long"]["width"], cfg["long"]["height"]
    else:
        spec, width, height = cfg["short"], cfg["short"]["width"], cfg["short"]["height"]

    sections = {s["id"]: s for s in script["sections"]}
    picked = beat_picks or [{"section": b["section"], "index": b["index"]} for b in narration["beats"]]
    by_key = {(b["section"], b["index"]): b for b in narration["beats"]}

    beats, entries = [], []
    per_section = narration.get("entries")
    placed = set()
    for pick in picked:
        section = sections.get(pick["section"])
        if section is None:
            continue
        source = section["beats"][pick["index"]]
        audio = by_key[(pick["section"], pick["index"])]
        card = dict(source.get("card") or {})
        beat_type = "hook" if section["kind"] == "hook" and pick["index"] == 0 else "card"
        if per_section is None:
            entries.append({"at": len(beats), "file": _rel(audio["file"]),
                            "tail": cfg["voice"]["tail_seconds"]})
        elif pick["section"] not in placed:
            # صوت القسم كله مرة واحدة عند أول بيت فيه — القسم متصل من غير تقطيع
            src = next(e for e in per_section if e["at"] == _section_first_index(narration, pick["section"]))
            entries.append({"at": len(beats), "file": _rel(src["file"]), "tail": src["tail"]})
            placed.add(pick["section"])
        beats.append({"type": beat_type, "duration": round(audio["duration"], 3),
                      "sentence": source.get("sentence") or "", "card": card})

    content = {
        "theme": cfg["theme"]["name"],
        "layout": "long" if kind == "long" else None,
        "meta": {"width": width, "height": height, "fps": spec["fps"], "name": script.get("slug", "video")},
        "brand": {"logo": "../assets/medad-logo.svg", "wordmark": {"ar": "مِداد", "en": "MEDAD"}},
        "audio": dict(_audio_block(cfg, _music_for(script)), narration=entries),
        "beats": beats,
        "end": _end_block(cfg, short=(kind == "short")),
    }
    if content["layout"] is None:
        content.pop("layout")
    return content


def expected_seconds(content):
    """المدة اللي الرندر هيطلعها: مدد البيوت + الـtail لكل بيت + الكارت الختامي."""
    beats = content.get("beats") or []
    total = sum(float(b.get("duration") or 0) for b in beats)
    for entry in (content.get("audio") or {}).get("narration") or []:
        total += float(entry.get("tail") or 0)
    total += float((content.get("end") or {}).get("duration") or 0)
    return round(total, 3)


def _section_file(narration, sid):
    for section in narration["sections"]:
        if section["id"] == sid:
            return section["file"]
    raise SystemExit("مفيش ملف صوت للقسم %s" % sid)


def write_content(content, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(content, f, ensure_ascii=False, indent=1)
    return path


def run_render(content_path, out_path, extra=None, timeout=5400):
    """بينده render.mjs من داخل _video. المسارات كلها نسبية لمجلد _video."""
    video_dir = config_mod.video_dir()
    cmd = ["node", "render.mjs", os.path.relpath(content_path, video_dir),
           os.path.relpath(out_path, video_dir)] + (extra or [])
    r = subprocess.run(cmd, cwd=video_dir, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise SystemExit("الرندر فشل:\n%s\n%s" % (r.stdout[-2000:], r.stderr[-2000:]))
    return {"out": out_path, "log": r.stdout[-4000:]}


FRAMES_RE = re.compile(r"rendering (\d+) frames")


def run_render_chunked(content_path, out_path, chunk=600, frame_dir=None, timeout=7200):
    """رندر على دفعات: كل دفعة فريمات في نفس المجلد، وبعدين ترميز واحد.

    الفيديو الطويل (٣ دقايق) بيطلع آلاف الفريمات، فالتقسيم بيحمي من نفاد الوقت
    أو الذاكرة وبيسمح بمتابعة التقدم.
    """
    import re as _re
    video_dir = config_mod.video_dir()
    frame_dir = frame_dir or os.path.join("/tmp", "medad-frames-%s" % os.path.basename(out_path))
    os.makedirs(frame_dir, exist_ok=True)
    total, first = None, 0
    logs = []
    while total is None or first < total:
        last = first + chunk - 1 if total is None else min(total - 1, first + chunk - 1)
        cmd = ["node", "render.mjs", os.path.relpath(content_path, video_dir),
               os.path.relpath(out_path, video_dir), "--frames", "%d-%d" % (first, last),
               "--frame-dir", frame_dir, "--frames-only"]
        r = subprocess.run(cmd, cwd=video_dir, capture_output=True, text=True, timeout=timeout)
        logs.append(r.stdout[-1500:])
        if r.returncode != 0:
            raise SystemExit("الرندر فشل عند الفريم %d:\n%s\n%s" % (first, r.stdout[-1500:], r.stderr[-1500:]))
        if total is None:
            m = FRAMES_RE.search(r.stdout)
            total = int(m.group(1)) if m else last + 1
        first = last + 1
    cmd = ["node", "render.mjs", os.path.relpath(content_path, video_dir),
           os.path.relpath(out_path, video_dir), "--encode-only", "--frame-dir", frame_dir]
    r = subprocess.run(cmd, cwd=video_dir, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise SystemExit("الترميز فشل:\n%s\n%s" % (r.stdout[-1500:], r.stderr[-1500:]))
    return {"out": out_path, "frames": total, "log": (r.stdout or "")[-3000:]}


def render_still(content_path, out_png, frame=30, timeout=600):
    """فريم واحد PNG — للكفرات والمصغرات."""
    video_dir = config_mod.video_dir()
    cmd = ["node", "render.mjs", os.path.relpath(content_path, video_dir),
           os.path.relpath(out_png, video_dir), "--only", str(frame)]
    r = subprocess.run(cmd, cwd=video_dir, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise SystemExit("رندر الفريم فشل:\n%s\n%s" % (r.stdout[-1500:], r.stderr[-1500:]))
    produced = out_png.replace(".png", "-f%d.png" % frame)
    if os.path.exists(produced):
        os.replace(produced, out_png)
    return out_png
