"""بوابة التخطيط: بوكسات النص الحقيقية من الرندر — الكارت فوق، الترجمة تحت، ومفيش تقاطع.

الرندر بيكتب <video>.layout.json جوه كل إطار بيعمل فيه حساب: بوكس كل كارت، وبوكسات
الترجمة اللي بتظهر وهو على الشاشة. البوابة بتقارنهم وتقيس المنطقة الآمنة.
"""
import json
import os

GAP_PX = 80          # مسافة أمان بين الكارت والترجمة (على ١٠٨٠ عرض)
TOP_SAFE = 0.08      # أعلى ٨٪ محجوز لواجهة التطبيقات
BOTTOM_SAFE = 0.14   # أسفل ١٤٪ محجوز


def load(path):
    layout_path = path.replace(".mp4", ".layout.json")
    if not os.path.exists(layout_path):
        return None, layout_path
    try:
        return json.load(open(layout_path, encoding="utf-8")), layout_path
    except Exception:
        return None, layout_path


def check(path, width, height, gap=GAP_PX, top_safe=TOP_SAFE, bottom_safe=BOTTOM_SAFE):
    """بيرجع (errors, checks)."""
    layout, layout_path = load(path)
    if layout is None:
        return ["ملف تخطيط الرندر مش موجود (%s) — مفيش قياس للبوكسات." % os.path.basename(layout_path)], {}

    errors = []
    max_gap_seen, overlaps, outside = None, 0, 0
    for row in layout:
        card = row.get("card") or {}
        caps = row.get("captions") or []
        beat = row.get("beat")
        # جوه حدود الكادر
        for name, box in [("كارت", card)] + [("ترجمة", c) for c in caps]:
            if not box:
                continue
            if box["top"] < 0 or box["bottom"] > height:
                outside += 1
                errors.append("بيت %s: %s خارج الكادر (%s)." % (beat, name, box))
        if not card or not caps:
            continue
        cap_top = min(c["top"] for c in caps)
        gap_now = cap_top - card["bottom"]
        if max_gap_seen is None or gap_now < max_gap_seen:
            max_gap_seen = gap_now
        if gap_now < 0:
            overlaps += 1
            errors.append("بيت %s: الكارت والترجمة بيتقاطعوا (%.0f بكسل)." % (beat, -gap_now))
        elif gap_now < gap:
            errors.append("بيت %s: المسافة بين الكارت والترجمة %.0f بكسل، والحد الأدنى %d."
                          % (beat, gap_now, gap))
        # المنطقة الآمنة: الترجمة مش في آخر ١٤٪، والكارت مش في أول ٨٪
        # المنطقة السفلية المحجوزة دي بتاعة الريلز العمودي؛ الأفقي بيقبل هامش أصغر
        safe = bottom_safe if height > width else 0.05
        if cap_top > 0 and max(c["bottom"] for c in caps) > height * (1 - safe):
            errors.append("بيت %s: الترجمة نازلة في المنطقة السفلية المحجوزة." % beat)
        if card["top"] < height * top_safe:
            errors.append("بيت %s: الكارت داخل في المنطقة العلوية المحجوزة." % beat)

    checks = {"layout_entries": len(layout), "min_card_caption_gap": max_gap_seen,
              "overlaps": overlaps, "outside_frame": outside}
    return errors, checks
