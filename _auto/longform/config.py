"""تحميل إعدادات مرحلة الفيديو من video_config.json — مفيش قيمة ثابتة في الكود."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
VIDEO_DIR = os.path.join(REPO, "_video")


def load(path=None):
    p = path or os.path.join(HERE, "video_config.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def blocklist(cfg):
    """قائمة العبارات الممنوعة: بترجع قائمة مسطحة (عبارة، تصنيف)."""
    p = os.path.join(HERE, cfg.get("blocklist_file") or "blocklist_phrases.json")
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    out = []
    for key, items in data.items():
        if key.startswith("_") or not isinstance(items, list):
            continue
        for phrase in items:
            if isinstance(phrase, str) and phrase.strip():
                out.append((phrase.strip(), key))
    return out


def video_dir():
    return VIDEO_DIR


def asset(rel):
    """مسار أصل داخل _video (الموسيقى، صورة الكارت الختامي…)."""
    return os.path.join(VIDEO_DIR, rel)
