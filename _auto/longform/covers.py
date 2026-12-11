"""الكفرات: cover_long.jpg 1280×720 و cover_short.jpg 1080×1920 من نفس القالب."""
import os
import subprocess

from . import render


def _thumb_content(script, cfg, width, height, tag):
    title = ((script.get("thumb") or {}).get("title") or script.get("title") or "").strip()
    words = title.split()
    if words:
        title = "[[%s]] %s" % (words[0], " ".join(words[1:])) if len(words) > 1 else "[[%s]]" % words[0]
    return {
        "theme": cfg["theme"]["name"],
        "meta": {"width": width, "height": height, "fps": 30, "name": "cover-%s" % tag},
        "brand": {"logo": "../assets/medad-logo.svg", "wordmark": {"ar": "مِداد", "en": "MEDAD"}},
        "beats": [{"type": "hook", "duration": 3.0,
                   "audience": (script.get("thumb") or {}).get("audience") or script.get("audience") or "",
                   "card": {"tone": "dark", "hero": True, "icon": "scale", "title": title,
                            "y": 130 if height > width else 0}}],
        "end": {"duration": 3.0, "tagline": cfg["end_card"]["tagline"], "button": cfg["end_card"]["button"],
                "name": cfg["end_card"]["name"],
                "lines": ["واتساب: %s" % cfg["end_card"]["whatsapp"], cfg["end_card"]["site"]]},
    }


def make(script, cfg, out_dir, content_dir):
    os.makedirs(out_dir, exist_ok=True)
    made = {}
    for tag, (width, height) in {"long": (1280, 720), "short": (1080, 1920)}.items():
        content = _thumb_content(script, cfg, width, height, tag)
        content_path = os.path.join(content_dir, "cover-%s.json" % tag)
        render.write_content(content, content_path)
        png = os.path.join(out_dir, "cover_%s.png" % tag)
        render.render_still(content_path, png, frame=30)
        jpg = png.replace(".png", ".jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", jpg], check=True)
        os.remove(png)
        made["cover_%s" % tag] = jpg
    return made
