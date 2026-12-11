"""اختبار تكامل: المرحلة كاملة على بيانات تجريبية — الحالات الخمس الإلزامية."""
import json

import pytest

from conftest import FakeAdapter, FakeLlm, FakeQuota
from discovery.discover import DiscoveryError, discover
from discovery.models import Candidate

TODAY = "2026-12-11"
GOOD = {"demand": 9, "gap": 9, "freshness": 5, "lead_value": 8}
MID = {"demand": 7, "gap": 7, "freshness": 4, "lead_value": 7}


def adapters():
    return [
        FakeAdapter("gsc", [
            Candidate("الصيغة التنفيذية", "gsc", rank=1, signals={"impressions": 300}),
            Candidate("عقوبة الشيك بدون رصيد", "gsc", rank=2),
        ]),
        FakeAdapter("rss", [
            Candidate("محمد صلاح يفتتح ملعب جديد", "rss", rank=1),
            Candidate("الخلع في القانون المصري", "rss", rank=2),
        ]),
        FakeAdapter("youtube", fail=True),
        FakeAdapter("seasonal", [Candidate("مصاريف الدراسة والمدارس", "seasonal", rank=1)]),
    ]


@pytest.fixture
def articles(tmp_path):
    art = tmp_path / "articles" / "khul-egypt"
    art.mkdir(parents=True)
    (art / "index.html").write_text("<h1>الخلع في القانون المصري</h1>", encoding="utf-8")
    return str(tmp_path / "articles")


def run(cfg, facts, store, articles, llm, quota=None):
    return discover(cfg, facts, today=TODAY, adapters=adapters(), llm=llm, store=store,
                    quota=quota or FakeQuota(50), articles_dir=articles,
                    published_slugs=[], log=lambda *_: None)


def test_full_run_picks_topic_with_facts_and_tolerates_failed_adapter(cfg, facts, store, articles):
    llm = FakeLlm(by_title={"الصيغة": GOOD, "الشيك": GOOD, "الخلع": GOOD,
                            "مصاريف": MID, "محمد صلاح": GOOD})
    chosen, result = run(cfg, facts, store, articles, llm)

    failed = [s for s in result.sources if not s["ok"]]
    assert any("youtube" in (s["source"] or "") for s in failed)
    assert any(s["ok"] for s in result.sources)
    assert chosen is not None

    assert chosen["title_ar"] != "الخلع في القانون المصري"
    assert "محمد صلاح" not in json.dumps(result.needs_facts, ensure_ascii=False)
    assert "محمد صلاح" not in llm.prompts[0]
    assert chosen["title_ar"] == "الصيغة التنفيذية"
    assert chosen["facts_ids"] == ["family-exec-formula-68"]
    # ٤) أي موضوع اتجرّب ومفيش له وقائع اتسجل في needs_facts بسبب واضح
    assert result.needs_facts, "لازم موضوع واحد على الأقل يتسجل محتاج وقائع"
    assert all(row.get("reason") for row in result.needs_facts)
    assert result.gemini_requests <= 2
    assert llm.calls <= 2


def test_no_topic_without_facts_and_reports_reason(cfg, facts, store, articles):
    only_uncovered = [FakeAdapter("gsc", [
        Candidate("عقوبة الشيك بدون رصيد", "gsc", rank=1),
        Candidate("الابتزاز الإلكتروني", "gsc", rank=2),
    ])]
    llm = FakeLlm(by_title={"الشيك": GOOD, "الابتزاز": GOOD})
    chosen, result = discover(cfg, facts, today=TODAY, adapters=only_uncovered, llm=llm,
                              store=store, quota=FakeQuota(50), articles_dir=articles,
                              published_slugs=[], log=lambda *_: None)
    assert chosen is None
    assert "وقائع" in result.reason
    assert len(result.needs_facts) == 2


def test_max_five_fact_attempts(cfg, facts, store, articles):
    uncovered = ["عقوبة الشيك بدون رصيد", "الابتزاز الإلكتروني", "مصاريف الدراسة والمدارس",
                 "عقد الإيجار التجاري", "التحكيم التجاري", "السجل التجاري",
                 "الضريبة العقارية", "التأمين على الحياة"]
    many = [FakeAdapter("gsc", [Candidate(t, "gsc", rank=i)
                                for i, t in enumerate(uncovered, 1)])]
    llm = FakeLlm(by_title={t: GOOD for t in uncovered})
    chosen, result = discover(cfg, facts, today=TODAY, adapters=many, llm=llm, store=store,
                              quota=FakeQuota(50), articles_dir=articles, published_slugs=[],
                              log=lambda *_: None)
    assert chosen is None
    assert len(result.needs_facts) == 5


def test_low_quota_defers_before_any_call(cfg, facts, store, articles):
    llm = FakeLlm()
    with pytest.raises(DiscoveryError) as err:
        run(cfg, facts, store, articles, llm, quota=FakeQuota(1))
    assert "مؤجل" in str(err.value)
    assert llm.calls == 0


def test_kill_switch_stops_everything(cfg, facts, store, articles, monkeypatch):
    monkeypatch.setenv("KILL_SWITCH", "true")
    with pytest.raises(SystemExit):
        run(cfg, facts, store, articles, FakeLlm())


def test_bad_json_retried_once_then_runs(cfg, facts, store, articles):
    llm = FakeLlm(by_title={"الصيغة": GOOD}, bad_times=1)
    chosen, result = run(cfg, facts, store, articles, llm)
    assert chosen is not None
    assert result.gemini_requests == 2


def test_no_candidates_reports_reason(cfg, facts, store, articles):
    chosen, result = discover(cfg, facts, today=TODAY, adapters=[FakeAdapter("gsc", [])],
                              llm=FakeLlm(), store=store, quota=FakeQuota(50),
                              articles_dir=articles, published_slugs=[], log=lambda *_: None)
    assert chosen is None and "مرشح" in result.reason
