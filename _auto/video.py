#!/usr/bin/env python3
"""إنتاج الريل: سكريبت → تعليق صوتي (Charon) → رندر بقالب القناة → MP4 + صورة مصغرة + SRT.

المونتاج نفسه في _video/render.mjs (قالب SPEC المعتمد). هنا بنجهّز المحتوى والصوت بس.
"""
import json
import os
import re
import subprocess

import llm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO_DIR = os.path.join(ROOT, "_video")
MARK = re.compile(r"\[\[\[?(.+?)\]\]\]?")


def spoken(sentence):
    """النص المنطوق: نشيل علامات التلوين والتظليل بس."""
    return MARK.sub(r"\1", sentence or "").strip()


def build_content(script, cfg, narration):
    beats = []
    for b in script["beats"]:
        card = dict(b.get("card") or {})
        beat = {"type": b.get("type", "card"), "duration": b.get("duration", 4),
                "sentence": b["sentence"], "card": card}
        if b.get("audience"):
            beat["audience"] = b["audience"]
        beats.append(beat)
    site = cfg["site"]
    return {
        "theme": "spec",
        "meta": {"width": 1080, "height": 1920, "fps": cfg["video"].get("fps", 30),
                 "name": script.get("slug", "reel")},
        "brand": {"logo": "../assets/medad-logo.svg", "wordmark": {"ar": "مِداد", "en": "MEDAD"}},
        "audio": {"music": "assets/music-bed-long.m4a", **({"narration": narration} if narration else {}),
                  "tail": 0.6, "underVoiceDb": 8, "duckDb": 20,
                  "targetLufs": -14, "truePeak": -1, "levelLines": True},
        "beats": beats,
        "end": {"duration": 4.0, "staticHold": 1.0, "tagline": _end_card()["tagline"],
                "button": "استشر الآن", "name": "الأستاذ محمود هشام، المحامي",
                "lines": ["واتساب: 01035718878", site["base_url"].replace("https://", "")],
                "disclaimer": "المحتوى للتوعية القانونية ولا يغني عن استشارة محامٍ"},
    }


def _mark_first(title):
    words = (title or "").split()
    if not words:
        return ""
    return "[[%s]]" % words[0] + (" " + " ".join(words[1:]) if len(words) > 1 else "")


def thumb_content(script, article, width, height, slug):
    t = script.get("thumb") or {}
    title = t.get("title") or article.get("thumb_title") or article["title"]
    return {
        "theme": "spec",
        "meta": {"width": width, "height": height, "fps": 30, "name": "thumb-%s" % slug},
        "brand": {"logo": "../assets/medad-logo.svg", "wordmark": {"ar": "مِداد", "en": "MEDAD"}},
        "beats": [{"type": "hook", "duration": 3.0, "audience": t.get("audience", ""),
                   "card": {"tone": "dark", "hero": True, "icon": "scale",
                            "title": _mark_first(title), "y": 130 if height > width else 0}}],
        "end": {"duration": 3.0, "tagline": _end_card()["tagline"], "button": "استشر الآن", "name": _end_card()["name"], "lines": ["واتساب: %s" % _end_card()["whatsapp"], _end_card()["site"]]},
    }


def narrate(script, cfg, slug, work_dir):
    """سطر سطر بـ TTS. بيرجع لستة إدخالات audio.narration لـ render.mjs."""
    os.makedirs(work_dir, exist_ok=True)
    entries = []
    for i, b in enumerate(script["beats"]):
        text = spoken(b["sentence"])
        if not text:
            continue
        path = os.path.join(work_dir, "b%02d.wav" % (i + 1))
        llm.speak(text, path, cfg["models"]["tts"], cfg["models"]["voice"])
        entries.append({"at": i, "file": os.path.relpath(path, VIDEO_DIR), "tail": 0.3})
    return entries


def run_render(content_path, out_path, extra=None):
    cmd = ["node", "render.mjs", content_path, out_path] + (extra or [])
    r = subprocess.run(cmd, cwd=VIDEO_DIR, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("الرندر فشل:\n%s\n%s" % (r.stdout[-1500:], r.stderr[-1500:]))
    return out_path


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def make_srt(script, work_dir, out_path, tail=0.6):
    """SRT تقديري من مدد التعليق الصوتي (نفس منطق الرندر: مدة السطر + tail)."""
    lines, t = [], 0.0
    for i, b in enumerate(script["beats"]):
        text = spoken(b["sentence"])
        dur = b.get("duration", 4)
        wav = os.path.join(work_dir, "b%02d.wav" % (i + 1))
        if os.path.exists(wav):
            d = probe(wav)
            if d:
                dur = max(d + 0.3, b.get("duration", 4))
        def stamp(x):
            h, rem = divmod(x, 3600)
            m, s = divmod(rem, 60)
            return ("%02d:%02d:%06.3f" % (h, m, s)).replace(".", ",")
        lines.append("%d\n%s --> %s\n%s\n" % (len(lines) + 1, stamp(t), stamp(t + dur - 0.1), text))
        t += dur
    open(out_path, "w", encoding="utf-8").write("\n".join(lines))
    return out_path


def with_title_beat(script, article):
    """أول ١.٥ ثانية كادر عنوان ثابت — يوتيوب بياخده كوفر، والناس تعرف الموضوع منه."""
    t = (script.get("thumb") or {}).get("title") or article.get("thumb_title") or article.get("title") or ""
    if not t:
        return script
    beats = list(script.get("beats") or [])
    if beats and beats[0].get("type") == "title":
        return script
    title_beat = {
        "type": "title", "duration": 1.5, "sentence": "",
        "card": {"tone": "dark", "hero": True, "icon": "scale", "title": _mark_first(t)},
    }
    out = dict(script)
    out["beats"] = [title_beat] + beats
    return out


def produce(script, article, cfg, slug):
    """بيرجع dict فيه مسارات الملفات اللي اتولدت."""
    script = with_title_beat(script, article)
    out_dir = os.path.join(VIDEO_DIR, "out")
    content_dir = os.path.join(VIDEO_DIR, "content", "auto")
    voice_dir = os.path.join(VIDEO_DIR, "voice-auto", slug)
    for d in (out_dir, content_dir):
        os.makedirs(d, exist_ok=True)

    narration = narrate(script, cfg, slug, voice_dir)
    content = build_content(script, cfg, narration)
    content_path = os.path.join(content_dir, "%s-vertical.json" % slug)
    json.dump(content, open(content_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    mp4 = os.path.join(out_dir, "%s-vertical-1080x1920.mp4" % slug)
    run_render(os.path.relpath(content_path, VIDEO_DIR), os.path.relpath(mp4, VIDEO_DIR))

    thumbs = {}
    for label, (w, h) in {"vertical": (1080, 1920), "wide": (1280, 720)}.items():
        tpath = os.path.join(content_dir, "thumb-%s-%s.json" % (slug, label))
        json.dump(thumb_content(script, article, w, h, slug), open(tpath, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        png = os.path.join(out_dir, "thumb-%s-%s.png" % (slug, label))
        run_render(os.path.relpath(tpath, VIDEO_DIR), os.path.relpath(png, VIDEO_DIR),
                   ["--frames", "30-30", "--frame-dir", os.path.join(out_dir, "frames-%s-%s" % (slug, label))])
        if not os.path.exists(png):
            cand = os.path.join(out_dir, "frames-%s-%s" % (slug, label), "f00030.png")
            if os.path.exists(cand):
                os.rename(cand, png)
        jpg = png.replace(".png", ".jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", jpg], check=True)
        thumbs[label] = jpg

    srt = make_srt(script, voice_dir, os.path.join(out_dir, "%s.srt" % slug))
    return {"mp4": mp4, "thumb_vertical": thumbs["vertical"], "thumb_wide": thumbs["wide"],
            "srt": srt, "content": content_path, "duration": probe(mp4)}
