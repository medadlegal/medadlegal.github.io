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
    broken = copy.deepcopy(facts)
    broken[0].pop("source_date", None)
    report = facts_gate.audit(broken)
    assert report["total"] == len(broken)
    assert any("source_date" in m["fields"] for m in report["missing_fields"])


def test_months_between():
    a = datetime.date(2025, 1, 15)
    assert facts_gate.months_between(a, datetime.date(2026, 1, 15)) == 12
    assert facts_gate.months_between(a, datetime.date(2025, 6, 1)) == 5


def _labour_library():
    base = {"area": "labour", "law": "قانون العمل 14/2025", "source": "الجريدة الرسمية",
            "source_date": "2025-05-03", "last_reviewed": "2026-12-11"}
    return [
        dict(base, id="labour-maternity-54", article="54", topic="إجازة الوضع",
             text="للعاملة الحق فى إجازة وضع أربعة أشهر، ولا يجوز إلزامها بساعات عمل إضافية."),
        dict(base, id="labour-overtime-121", article="121", topic="أجر ساعات التشغيل الإضافية",
             text="يستحق العامل أجرا عن ساعات التشغيل الإضافية لا يقل عن 35% للنهار و70% لليل."),
    ]


def test_topic_must_match_not_just_shared_words():
    """كلمة «إضافية» في مادة إجازة الوضع مش دليل إن المادة عن الأجر الإضافي."""
    ok, matched, _ = facts_gate.find_facts("الأجر الإضافي في قانون العمل الجديد", "labour",
                                           _labour_library(), today="2026-12-11")
    assert ok
    assert "labour-maternity-54" not in [f["id"] for f in matched]


def test_closest_fact_comes_first():
    ok, matched, _ = facts_gate.find_facts("أجر ساعات التشغيل الإضافية", "labour",
                                           _labour_library(), today="2026-12-11")
    assert ok and matched[0]["id"] == "labour-overtime-121"


def test_overtime_pay_has_no_facts_until_the_library_has_121(facts):
    """مادة 121 و123 مش في المكتبة لسه — البوابة لازم تقول «مفيش وقائع» مش تستشهد بمادة تانية.

    لما الورقة بتاعة الأجر تدخل المكتبة، الاختبار ده يتحدّث ويطلب 121 و123.
    """
    ok, matched, why = facts_gate.find_facts("الأجر الإضافي في قانون العمل الجديد", "labour",
                                             facts, today="2026-12-11")
    assert ok is False
    assert matched == []
    assert "مفيش وقائع" in why


def test_unfair_dismissal_has_no_facts_until_the_library_has_165(facts):
    """مادة 165 مش في المكتبة لسه — مفيش استشهاد بمادة 55 عن إجازة الوضع بدالها."""
    ok, matched, why = facts_gate.find_facts("التعويض عن الفصل التعسفي", "labour",
                                             facts, today="2026-12-11")
    assert ok is False
    assert matched == []


def test_notice_before_termination_still_matches_157(facts):
    ok, matched, _ = facts_gate.find_facts("مدة الإخطار قبل إنهاء عقد العمل", "labour",
                                           facts, today="2026-12-11")
    assert ok and matched[0]["article"] == "157"


def test_probation_still_matches_90(facts):
    ok, matched, _ = facts_gate.find_facts("فترة الاختبار", "labour", facts, today="2026-12-11")
    assert ok and matched[0]["article"] == "90"


def test_single_topic_word_is_not_a_match():
    """كلمة واحدة من الموضوع (زي «عمل» من «قانون العمل») مش دليل مطابقة."""
    base = {"area": "labour", "law": "قانون العمل 14/2025", "source": "الجريدة الرسمية",
            "source_date": "2025-05-03", "last_reviewed": "2026-12-11"}
    lib = [dict(base, id="labour-remote-96", article="96", topic="أنماط العمل الجديدة ومنها العمل عن بعد",
                text="يعتبر نمطا جديدا من أنماط العمل كل عمل يقوم به العامل بطريقة غير تقليدية.")]
    ok, matched, _ = facts_gate.find_facts("الأجر الإضافي في قانون العمل الجديد", "labour",
                                           lib, today="2026-12-11")
    assert ok is False and matched == []
