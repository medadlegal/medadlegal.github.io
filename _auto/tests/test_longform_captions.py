"""الترجمة: بناء SRT، وفحص التداخل والطول والتزامن."""
import os

from longform import captions


def test_build_and_parse_roundtrip(tmp_path):
    beats = [{"text": "السطر الأول", "start": 0.0, "duration": 3.0},
             {"text": "السطر التاني", "start": 3.0, "duration": 4.0}]
    path = captions.build(beats, str(tmp_path / "x.srt"))
    cues = captions.parse(path)
    assert [c["text"] for c in cues] == ["السطر الأول", "السطر التاني"]
    assert cues[1]["start"] == 3.0
    assert cues[1]["end"] == 7.0 - 0.08


def test_overlap_is_reported(tmp_path):
    path = tmp_path / "bad.srt"
    path.write_text("1\n00:00:00,000 --> 00:00:05,000\nأ\n\n2\n00:00:04,000 --> 00:00:08,000\nب\n",
                    encoding="utf-8")
    errors, checks = captions.check(str(path), expected_cues=2)
    assert any("بيتداخل" in e for e in errors)
    assert checks["cues"] == 2


def test_missing_file_is_reported(tmp_path):
    errors, _ = captions.check(str(tmp_path / "nope.srt"))
    assert errors and "مش موجود" in errors[0]


def test_long_line_is_wrapped_at_build(tmp_path):
    long_line = "كلمة " * 40
    path = captions.build([{"text": long_line, "start": 0.0, "duration": 5.0}],
                          str(tmp_path / "l.srt"), max_chars=40)
    cues = captions.parse(path)
    assert len(cues) == 1
    assert all(len(line) <= 40 for line in cues[0]["text"].split("\n"))
    assert len(cues[0]["text"].split("\n")) > 1


def test_single_word_longer_than_limit_is_reported(tmp_path):
    word = "ا" * 30
    path = captions.build([{"text": word, "start": 0.0, "duration": 5.0}],
                          str(tmp_path / "l.srt"), max_chars=20)
    errors, _ = captions.check(path, cfg={"gates": {"max_caption_chars": 20}})
    assert any("أطول" in e for e in errors)


def test_words_per_second():
    assert captions.words_per_second("كلمة كلمة كلمة كلمة", 2.0) == 2.0
    assert captions.words_per_second("كلمة", 0) is None
