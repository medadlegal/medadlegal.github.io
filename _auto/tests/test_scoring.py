"""التقييم: الشكل، الأوزان، وإعادة المحاولة الواحدة."""
import pytest

from discovery import scoring


def test_final_score_weights():
    s = {"demand": 10, "gap": 10, "freshness": 0, "lead_value": 0}
    assert scoring.final_scores(s) == pytest.approx(6.0)


def test_parse_scores_accepts_dict_and_list():
    rows = [{"i": 1, "demand": 8, "gap": 7, "freshness": 5, "lead_value": 9}]
    assert scoring.parse_scores({"scores": rows}, 3)[1]["demand"] == 8.0
    assert scoring.parse_scores(rows, 3)[1]["lead_value"] == 9.0


def test_parse_scores_clamps_and_rejects():
    rows = [{"i": 1, "demand": 42, "gap": -3, "freshness": 5, "lead_value": 5}]
    parsed = scoring.parse_scores(rows, 1)[1]
    assert parsed["demand"] == 10.0 and parsed["gap"] == 0.0
    with pytest.raises(scoring.ScoringError):
        scoring.parse_scores([], 3)
    with pytest.raises(scoring.ScoringError):
        scoring.parse_scores([{"i": 1, "demand": "كتير"}], 1)


def test_prompt_lists_candidates():
    from discovery.models import Topic
    topics = [Topic(key="k", title_ar="عقوبة الشيك", area="commercial",
                    sources=["gsc"], signals={"impressions": 120, "ctr": 0.01})]
    text = scoring.build_prompt(topics, "2026-12-12")
    assert "عقوبة الشيك" in text and "2026-12-12" in text
    assert "{{CANDIDATES}}" not in text


def test_retry_once_then_success():
    from discovery.models import Topic
    topics = [Topic(key="k%d" % i, title_ar="موضوع %d" % i, area="civil",
                    sources=["rss"]) for i in range(3)]

    class Llm:
        calls = 0

        def generate_json(self, prompt, model, temperature=0.2, tries=2):
            self.calls += 1
            if self.calls == 1:
                return {"scores": "خراب"}
            return {"scores": [{"i": i, "demand": 5, "gap": 5, "freshness": 5, "lead_value": 5}
                               for i in range(1, 4)]}

    llm = Llm()
    attempts = scoring.score_topics(topics, {"weights": scoring.DEFAULT_WEIGHTS,
                                             "_model": "m"}, "2026-12-12", llm,
                                    log=lambda *_: None)
    assert attempts == 2
    assert topics[0].final_score == pytest.approx(5.0)


def test_fails_after_two_attempts():
    from discovery.models import Topic
    topics = [Topic(key="k", title_ar="موضوع", area="civil", sources=["rss"])]

    class Bad:
        calls = 0

        def generate_json(self, *a, **k):
            self.calls += 1
            return {"scores": "خراب"}

    llm = Bad()
    with pytest.raises(scoring.ScoringError):
        scoring.score_topics(topics, {"weights": scoring.DEFAULT_WEIGHTS, "_model": "m"},
                             "2026-12-12", llm, log=lambda *_: None)
    assert llm.calls == 2


def test_angle_goes_to_signals_not_scores():
    from discovery.models import Topic
    topics = [Topic(key="k", title_ar="عقوبة الشيك", area="commercial", sources=["gsc"])]

    class Llm:
        def generate_json(self, *a, **k):
            return {"scores": [{"i": 1, "demand": 8, "gap": 8, "freshness": 3,
                                "lead_value": 8, "angle": "الفرق بين الحبس والغرامة"}]}

    scoring.score_topics(topics, {"weights": scoring.DEFAULT_WEIGHTS, "_model": "m"},
                         "2026-12-12", Llm(), log=lambda *_: None)
    assert topics[0].signals["angle"] == "الفرق بين الحبس والغرامة"
    assert "angle" not in topics[0].scores


def test_bucket_of():
    from discovery.models import Topic
    assert scoring.bucket_of(Topic(key="a", title_ar="x", area=None, sources=[],
                                   is_new_law=True)) == "trending"
    assert scoring.bucket_of(Topic(key="a", title_ar="x", area=None, sources=[])) == "evergreen"
