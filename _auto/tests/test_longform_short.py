"""اختيار بيوت الـShort: هوك الأول، ٢-٣ نقاط، خطوة واحدة، وطول داخل الحدود."""
import json
import os

import pytest

from longform import config as config_mod, short_select

CFG = config_mod.load()
AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_script(points=4, steps=1):
    sections = [{"id": "hook", "kind": "hook", "beats": [{"sentence": "سؤال؟", "card": {"title": "سؤال"}}]},
                {"id": "context", "kind": "context", "beats": [{"sentence": "سياق", "card": {"title": "سياق"}}]}]
    for i in range(points):
        sections.append({"id": "point-%d" % (i + 1), "kind": "point",
                         "beats": [{"sentence": "نقطة رقم %d" % (i + 1),
                                    "card": {"title": "المادة %d" % (i + 1) if i == 0 else "نقطة"}}]})
    if steps:
        sections.append({"id": "steps", "kind": "steps",
                         "beats": [{"sentence": "خطوة عملية", "card": {"title": "خطوة"}}]})
    sections.append({"id": "disclaimer", "kind": "disclaimer",
                     "beats": [{"sentence": "تنبيه", "card": {"title": "تنبيه"}}]})
    return {"slug": "t", "sections": sections}


def make_beats(script, seconds):
    return [{"section": s["id"], "index": i, "text": b["sentence"], "duration": seconds}
            for s in script["sections"] for i, b in enumerate(s["beats"])]


def test_hook_is_first_and_step_is_included():
    script = make_script()
    pick = short_select.select(script, make_beats(script, 7.0), CFG)
    assert pick["ok"], pick["errors"]
    assert pick["beats"][0]["section"] == "hook"
    assert any(b["section"] == "steps" for b in pick["beats"])
    assert 30 <= pick["seconds"] <= 55


def test_point_with_a_number_on_screen_comes_first():
    script = make_script()
    pick = short_select.select(script, make_beats(script, 7.0), CFG)
    point_ids = [b["section"] for b in pick["beats"] if b["section"].startswith("point")]
    assert point_ids[0] == "point-1"


def test_long_beats_are_dropped_to_stay_under_the_limit():
    script = make_script()
    pick = short_select.select(script, make_beats(script, 13.0), CFG)
    assert pick["seconds"] <= CFG["short"]["max_seconds"]


def test_too_short_result_is_rejected():
    script = make_script()
    pick = short_select.select(script, make_beats(script, 1.0), CFG)
    assert not pick["ok"]
    assert any("أقل من الحد الأدنى" in e for e in pick["errors"])


def test_missing_hook_is_rejected():
    script = make_script()
    script["sections"] = [s for s in script["sections"] if s["kind"] != "hook"]
    pick = short_select.select(script, make_beats(script, 7.0), CFG)
    assert not pick["ok"]
    assert any("هوك" in e for e in pick["errors"])


def test_missing_steps_is_rejected():
    script = make_script(steps=0)
    pick = short_select.select(script, make_beats(script, 7.0), CFG)
    assert not pick["ok"]
    assert any("خطوات" in e for e in pick["errors"])


def test_extra_hook_beats_fill_a_short_result():
    """لو النتيجة أقصر من الحد الأدنى، بيت الهوك التاني بيدخل بدل ما نزوّد نقطة زيادة."""
    script = make_script()
    script["sections"][0]["beats"].append({"sentence": "بيت هوك تاني", "card": {"title": "تاني"}})
    pick = short_select.select(script, make_beats(script, 5.0), CFG)
    assert pick["ok"], pick["errors"]
    hook_beats = [b for b in pick["beats"] if b["section"] == "hook"]
    assert len(hook_beats) == 2
    assert pick["seconds"] >= CFG["short"]["min_seconds"]
    assert pick["points"] <= CFG["short"]["max_points"]


def test_fixture_pick_keeps_two_or_three_points():
    script = json.load(open(os.path.join(AUTO, "longform", "fixtures", "notice-period-script.json"),
                            encoding="utf-8"))
    beats = [{"section": s["id"], "index": i, "text": b["sentence"], "duration": 7.5}
             for s in script["sections"] for i, b in enumerate(s["beats"])]
    pick = short_select.select(script, beats, CFG)
    assert pick["ok"], pick["errors"]
    assert 2 <= pick["points"] <= 3
    assert 30 <= pick["seconds"] <= 55
