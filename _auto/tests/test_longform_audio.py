"""الصوت المتصل: قسم واحد لكل طلب TTS، مفيش تقطيع بيت بيت، وبوابة استمرارية."""
import json
import os
import subprocess

import pytest

from longform import audiogate, narration, spelling

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cfg(**kw):
    cfg = {"gemini": {"daily_request_limit": 20},
           "voice": {"model": "gemini-3.8-flash-tts", "name": "Charon",
                     "section_gap_seconds": 0.4, "max_requests_per_run": 10},
           "gates": {"max_silence_seconds": 1.5, "medium_silence_seconds": 0.6,
                     "max_medium_silences": 2, "min_rms_db": -45}}
    cfg.update(kw)
    return cfg


SCRIPT = {"sections": [
    {"id": "hook", "kind": "hook", "beats": [{"sentence": "كلمة كلمة كلمة"}, {"sentence": "كلمة كلمة"}]},
    {"id": "point-1", "kind": "point", "beats": [{"sentence": "كلمة كلمة كلمة كلمة"}]},
]}

DURATIONS = {"hook": 10.0, "point-1": 5.0}


def _speak(text, path, model, voice):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(b"RIFF")


def test_one_tts_request_per_section_and_no_cutting(tmp_path):
    out = narration.narrate(SCRIPT, _cfg(), str(tmp_path), speak=_speak,
                            probe=lambda p: DURATIONS[os.path.basename(p).replace(".wav", "")])
    assert out["requests"] == 2
    assert len(out["sections"]) == 2
    # صوت كل بيت هو ملف القسم نفسه — مفيش ملفات مقطوعة
    for beat in out["beats"]:
        assert beat["file"] == out["sections"][0]["file"] or beat["file"] == out["sections"][1]["file"]
    # بيوت القسم الواحد مجموعها = مدة القسم بالظبط
    hook = [b for b in out["beats"] if b["section"] == "hook"]
    assert abs(sum(b["duration"] for b in hook) - 10.0) < 0.01
    point = [b for b in out["beats"] if b["section"] == "point-1"]
    assert abs(sum(b["duration"] for b in point) - 5.0) < 0.01


def test_entries_are_one_per_section_with_a_gap(tmp_path):
    out = narration.narrate(SCRIPT, _cfg(), str(tmp_path), speak=_speak,
                            probe=lambda p: DURATIONS[os.path.basename(p).replace(".wav", "")])
    assert [e["at"] for e in out["entries"]] == [0, 2]
    assert out["entries"][0]["tail"] == 0.4
    assert out["entries"][-1]["tail"] == 0.0
    assert abs(out["total"] - 15.4) < 0.01


def _wav(path, spec):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", spec,
                    "-ar", "24000", "-ac", "1", path], check=True)


def test_clean_section_passes(tmp_path):
    p = str(tmp_path / "clean.wav")
    _wav(p, "sine=frequency=220:duration=6")
    res = audiogate.check_sections([{"id": "hook", "file": p, "duration": 6.0}], _cfg())
    assert res["ok"], res["errors"]


def test_long_silence_inside_a_section_is_rejected(tmp_path):
    p = str(tmp_path / "cut.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", "sine=frequency=220:duration=2",
                    "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono:d=3",
                    "-f", "lavfi", "-i", "sine=frequency=220:duration=2",
                    "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1",
                    "-ar", "24000", "-ac", "1", p], check=True)
    res = audiogate.check_sections([{"id": "hook", "file": p, "duration": 7.0}], _cfg())
    assert not res["ok"]
    assert any("سكوت" in e for e in res["errors"])


def test_spelling_fix_and_check():
    script = {"sections": [{"heading": "الإيجار القديم", "beats": [
        {"sentence": "الأماكن المؤجرة لغرض السكنى", "card": {"title": "غير سكنى", "lines": []}}]}],
        "thumb": {"title": "سكنى"}}
    fixed = spelling.fix_script(script)
    assert spelling.check(fixed)[0] == []
    assert "سكني" in fixed["sections"][0]["beats"][0]["sentence"]
    assert spelling.check(script)[0]


def test_short_is_independent_and_90_to_120_seconds():
    cfg = json.load(open(os.path.join(AUTO, "longform", "video_config.json"), encoding="utf-8"))
    assert cfg["short"]["min_seconds"] == 90 and cfg["short"]["max_seconds"] == 120
    assert cfg["short"].get("independent") is True
    assert cfg["short_script"]["max_words"] <= 340
