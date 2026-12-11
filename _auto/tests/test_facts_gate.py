"""بوابة الوقائع: مفيش موضوع بلا وقائع موثقة وحديثة."""
import copy
import datetime

from discovery import facts_gate


def test_matching_fact_passes(facts):
    ok, matched, why = facts_gate.find_facts("الصيغة التنفيذية", "family", facts,
                                             today="2026-12-11")
    assert ok and matched and not why
    assert matched[0]["id"] == "family-exec-formula-68"


def test_no_area_and_no_match_rejected(facts):
    ok, matched, why = facts_gate.find_facts("عقوبة الشيك بدون رصيد", None, facts,
                                             today="2026-12-11")
    assert not ok and "وقائع" in why


def test_area_without_facts_rejected(facts):
    ok, _, why = facts_gate.find_facts("عقوبة الشيك بدون رصيد", "commercial", facts,
                                       today="2026-12-11")
    assert not ok and "مفيش وقائع" in why


def test_area_with_facts_but_other_topic_rejected(facts):
    ok, _, why = facts_gate.find_facts("عقوبة السب والقذف على فيسبوك", "family", facts,
                                       today="2026-12-11")
    assert not ok
    assert "الموضوع نفسه" in why


def test_unknown_area_still_matches_by_topic(facts):
    ok, matched, _ = facts_gate.find_facts("الصيغة التنفيذية", None, facts, today="2026-12-11")
    assert ok and matched[0]["id"] == "family-exec-formula-68"


def test_unknown_area_rejects_unrelated_topic(facts):
    ok, _, why = facts_gate.find_facts("عقوبة الشيك بدون رصيد", None, facts,
                                       today="2026-12-11")
    assert not ok and "مفيش وقائع" in why


def test_stale_facts_rejected(facts):
    stale = copy.deepcopy(facts)
    for f in stale:
        f["last_reviewed"] = "2024-01-01"
    ok, _, why = facts_gate.find_facts("الصيغة التنفيذية", "family", stale, 12, "2026-12-11")
    assert not ok and "مراجعة" in why


def test_legacy_verified_on_counts_as_review(facts):
    legacy = copy.deepcopy(facts)
    for f in legacy:
        f.pop("last_reviewed", None)
    ok, matched, _ = facts_gate.find_facts("الصيغة التنفيذية", "family", legacy, 12, "2026-12-11")
    assert ok and matched


def test_audit_reports_missing_fields(facts):
    report = facts_gate.audit(facts)
    assert report["total"] == len(facts)
    assert any("source_date" in m["fields"] for m in report["missing_fields"])


def test_months_between():
    a = datetime.date(2025, 1, 15)
    assert facts_gate.months_between(a, datetime.date(2026, 1, 15)) == 12
    assert facts_gate.months_between(a, datetime.date(2025, 6, 1)) == 5
