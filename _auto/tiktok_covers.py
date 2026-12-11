"""أغلفة تيك توك: 1080×1440 (٣:٤) من نفس قالب صور القناة المصغرة."""
import json
import os
import subprocess
import sys

sys.path.insert(0, "/tmp/medad-daily/_auto")
from longform import config as config_mod, render  # noqa: E402

OUT = "/tmp/medad-daily/out/tiktok-covers"
CONTENT = "/tmp/medad-daily/_video/content/tiktok"
W, H = 1080, 1440

POSTS = [
    ("7717849139903614229", "mirath", "قانون الميراث", "scale",
     "[[حاسبة]] الميراث: نصيب كل وارث بالمادة"),
    ("7717753842170891572", "nafaqa", "النفقة الزوجية", "document",
     "[[النفقة]] بتتحسب إزاي؟ وأقصى نسبة خصم من المرتب"),
    ("7717282674787831058", "khul-children", "الخلع والحضانة", "child",
     "[[الخلع]] مش تنازل عن ولادك"),
    ("7717282178815593736", "custody-bill", "مشروع قانون الأسرة", "child",
     "[[الحضانة]] في مشروع قانون الأسرة الجديد"),
    ("7717076761145625876", "khul-article-20", "المادة 20 من القانون 1 لسنة 2000", "gavel",
     "[[الخلع]] والمادة 20: إيه اللي بتقوله؟"),
    ("7716535495597051157", "sab-qazf", "قانون العقوبات", "warn",
     "[[السب والقذف]] على فيسبوك: امتى يبقى جريمة؟"),
    ("7716471215216446741", "trust-receipt", "إيصال الأمانة", "pen",
     "[[إيصال الأمانة]]: الاسم مش اللي بيسجنك"),
    ("7716324222879927573", "darar-divorce", "الطلاق للضرر", "gavel",
     "[[الطلاق للضرر]]: إمتى يحق للزوجة تطلبه؟"),
]


def content_for(kicker, title, icon):
    cfg = config_mod.load()
    return {
        "theme": cfg["theme"]["name"],
        "meta": {"width": W, "height": H, "fps": 30, "name": "tiktok-cover"},
        "brand": {"logo": "../assets/medad-logo.svg",
                  "wordmark": {"ar": "مِداد", "en": "MEDAD"}},
        "beats": [{"type": "hook", "duration": 3.0, "audience": kicker,
                   "card": {"tone": "dark", "hero": True, "icon": icon,
                            "title": title, "y": 430}}],
        "end": {"duration": 3.0, "tagline": cfg["end_card"]["tagline"],
                "button": cfg["end_card"]["button"], "name": cfg["end_card"]["name"],
                "lines": []},
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(CONTENT, exist_ok=True)
    made = []
    for vid, slug, kicker, icon, title in POSTS:
        cpath = os.path.join(CONTENT, "%s.json" % slug)
        with open(cpath, "w", encoding="utf-8") as f:
            json.dump(content_for(kicker, title, icon), f, ensure_ascii=False, indent=1)
        png = os.path.join(OUT, "tiktok-%s.png" % slug)
        render.render_still(cpath, png, frame=30)
        jpg = png.replace(".png", ".jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "2", jpg], check=True)
        os.remove(png)
        made.append({"video_id": vid, "slug": slug, "cover": jpg})
        print("OK", slug, jpg, os.path.getsize(jpg))
    print(json.dumps(made, ensure_ascii=False))


if __name__ == "__main__":
    main()
