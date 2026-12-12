"""كابشن بتوقيت مقاس (wordTimes): المقاطع من توقيت الكلمات، والرجوع للتقدير من غيره."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from longform import captions  # noqa: E402


def _beats(**kw):
    return [dict({"text": "عندك شقة قديمة مؤجرة؟ خد بالك من حاجة.", "start": 0.0, "duration": 4.0}, **kw)]


def test_captions_without_word_times_keep_beat_duration(tmp_path):
    p = str(tmp_path / "a.srt")
    captions.build(_beats(), p)
    raw = open(p, encoding="utf-8").read()
    assert raw.count("-->") == 1
    assert "00:00:00,000 --> 00:00:03,920" in raw


def test_captions_with_word_times_split_by_measured_words(tmp_path):
    times = [0.0, 0.4, 0.72, 1.12, 2.1, 2.46, 2.9, 3.3]
    p = str(tmp_path / "b.srt")
    captions.build(_beats(wordTimes=times), p)
    raw = open(p, encoding="utf-8").read()
    assert raw.count("-->") >= 2
    assert "00:00:00,000 --> 00:00:02,080" in raw  # المقطع الأول بيقف عند بداية «خد»
    cues = captions.parse(p)
    assert cues[0]["start"] < cues[1]["start"]


def test_captions_word_times_length_mismatch_falls_back(tmp_path):
    p = str(tmp_path / "c.srt")
    captions.build(_beats(wordTimes=[0.0, 1.0]), p)  # عدد غلط
    raw = open(p, encoding="utf-8").read()
    assert raw.count("-->") == 1
