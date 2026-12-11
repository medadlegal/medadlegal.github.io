"""الاقتراح اليومي: «مؤهل» = قابل للشغل فعلًا بعد بوابة الوقائع ومنع التكرار."""
import propose_today


BASE = {"area": "labour", "law": "قانون العمل 14/2025", "source": "الجريدة الرسمية",
        "source_date": "2025-05-03", "last_reviewed": "2026-12-11"}

FACTS = [
    dict(BASE, id="labour-probation-90", article="90", topic="فترة الاختبار",
         text="تحدد فترة الاختبار فى عقد العمل لمدة لا تزيد على ثلاثة أشهر."),
]


def cfg(*topics):
    return {"topics": list(topics)}


def topic(slug, angle, area="labour"):
    return {"slug": slug, "angle": angle, "area": area}


def run(cfg_data, facts, tmp_path, monkeypatch, recent=None):
    monkeypatch.setattr("dedup.covered", lambda text, **kw: (False, ""))
    return propose_today.build(cfg_data, facts, recent or set(), root=str(tmp_path),
                               today=__import__("datetime").date(2026, 12, 11))


def test_topic_with_matching_facts_is_eligible(tmp_path, monkeypatch):
    out = run(cfg(topic("probation-egypt", "فترة الاختبار في عقد العمل")), FACTS, tmp_path, monkeypatch)
    assert [r["slug"] for r in out["top"]] == ["probation-egypt"]
    assert out["top"][0]["facts_count"] == 1
    assert out["blocked"] == []


def test_topic_without_facts_is_not_shown_as_a_proposal(tmp_path, monkeypatch):
    out = run(cfg(topic("inheritance-basics-egypt", "الإرث وإعلان الوراثة", area="labour")),
              FACTS, tmp_path, monkeypatch)
    assert out["top"] == []
    assert out["eligible"] == 0
    assert out["blocked"][0]["slug"] == "inheritance-basics-egypt"
    assert "مفيش وقائع" in out["blocked"][0]["dup_reason"]


def test_skipped_topic_is_not_a_proposal(tmp_path, monkeypatch):
    out = run(cfg(topic("probation-egypt", "فترة الاختبار في عقد العمل")),
              FACTS, tmp_path, monkeypatch)
    assert out["top"][0]["slug"] == "probation-egypt"
    monkeypatch.setattr("dedup.skip_reason", lambda slug, path=None: "قرار المستشار")
    out = run(cfg(topic("probation-egypt", "فترة الاختبار في عقد العمل")),
              FACTS, tmp_path, monkeypatch)
    assert out["top"] == []
    assert "متخطى بقرار" in out["blocked"][0]["dup_reason"]


def test_topic_with_existing_article_page_is_ignored(tmp_path, monkeypatch):
    page = tmp_path / "articles" / "probation-egypt"
    page.mkdir(parents=True)
    (page / "index.html").write_text("<h1>منشور</h1>", encoding="utf-8")
    out = run(cfg(topic("probation-egypt", "فترة الاختبار في عقد العمل")), FACTS, tmp_path, monkeypatch)
    assert out["top"] == [] and out["blocked"] == []


def test_recently_published_topic_is_not_a_proposal(tmp_path, monkeypatch):
    out = run(cfg(topic("probation-egypt", "فترة الاختبار في عقد العمل")),
              FACTS, tmp_path, monkeypatch, recent={"probation-egypt"})
    assert out["top"] == []
    assert "اتنشر في آخر ٣٠ يوم" in out["blocked"][0]["dup_reason"]
