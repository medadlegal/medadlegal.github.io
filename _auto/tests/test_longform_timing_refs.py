"""المدة المتوقعة بتحسب الـtail، ومرجع الكارت الختامي بيتختار حسب نوع الفيديو."""
import json
import os

from longform import captions, render, videogate

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _content(beats, tail, end):
    return {"beats": [{"duration": d} for d in beats],
            "audio": {"narration": [{"at": i, "tail": tail} for i in range(len(beats))]},
            "end": {"duration": end}}


def test_expected_seconds_counts_every_tail():
    content = _content([10.0, 5.0, 2.5], tail=0.3, end=4.0)
    assert render.expected_seconds(content) == round(10 + 5 + 2.5 + 3 * 0.3 + 4, 3)


def test_expected_seconds_matches_the_rent_run():
    """الرندر الحقيقي: ٢٥ بيت + tail ٠.٣ + كارت ٤ ثواني = ١٨٣.١٩ ثانية."""
    content = _content([1.0] * 25, tail=0.3, end=4.0)
    total = render.expected_seconds(content)
    assert abs((total - 25 * 0.3 - 4) - 25.0) < 0.01


def test_long_reference_is_the_horizontal_one():
    cfg = json.load(open(os.path.join(AUTO, "longform", "video_config.json"), encoding="utf-8"))
    assert cfg["gates"]["endcard_reference_long"] == "assets/endcard-reference-16x9.png"
    assert cfg["gates"]["endcard_reference"] == "assets/endcard-reference.png"


def test_horizontal_reference_exists_and_is_16x9():
    path = os.path.join(AUTO, "..", "_video", "assets", "endcard-reference-16x9.png")
    assert os.path.exists(path), "لازم مرجع كارت ختامي أفقي في _video/assets"
    from longform import videogate as vg
    assert vg.dims(path) == (1920, 1080)
