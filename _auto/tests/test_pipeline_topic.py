"""ربط الاكتشاف بالخط: اختيار الوقائع وملف القرار."""
import json

import pipeline


def test_facts_by_ids_first(facts):
    topic = {"slug": "x", "area": None, "facts_ids": ["family-exec-formula-68"]}
    picked = pipeline._facts_for_topic(topic, facts)
    assert [f["id"] for f in picked] == ["family-exec-formula-68"]


def test_facts_fall_back_to_area(facts):
    topic = {"slug": "x", "area": "family"}
    picked = pipeline._facts_for_topic(topic, facts)
    assert picked and all(f["area"] == "family" for f in picked)


def test_no_facts_returns_empty(facts):
    assert pipeline._facts_for_topic({"slug": "x", "area": "commercial"}, facts) == []


def test_topic_from_file(tmp_path):
    path = tmp_path / "decision.json"
    path.write_text(json.dumps({"run_date": "2026-12-12", "chosen_by": "me",
                                "topic": {"slug": "nfqh-alah", "area": "family",
                                          "title_ar": "نفقة العدة"}}, ensure_ascii=False),
                    encoding="utf-8")
    topic = pipeline.topic_from_file(str(path))
    assert topic["slug"] == "nfqh-alah"
    assert topic["angle"] == "نفقة العدة"


def test_topic_from_file_rejects_empty(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"topic": {}}), encoding="utf-8")
    try:
        pipeline.topic_from_file(str(path))
    except SystemExit as e:
        assert "slug" in str(e)
    else:
        raise AssertionError("لازم يرفض ملف من غير slug")
