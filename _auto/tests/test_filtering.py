"""الدمج، الاستبعاد، والدرجة الأولية."""
from discovery import filtering
from discovery.models import Candidate


def cand(title, source, **kw):
    return Candidate(title_ar=title, source=source, **kw)


def test_group_merges_similar_titles():
    topics = filtering.group([
        cand("عقوبة الشيك بدون رصيد", "gsc"),
        cand("الشيك بدون رصيد عقوبتها إيه", "google_suggest"),
        cand("حضانة الأولاد بعد الطلاق", "youtube"),
    ])
    assert len(topics) == 2
    merged = [t for t in topics if "شيك" in t.title_ar][0]
    assert merged.sources == ["google_suggest", "gsc"]
    assert merged.members == 2


def test_group_keeps_area_from_members():
    topics = filtering.group([cand("نفقة الزوجة", "gsc"), cand("نفقة الزوجه", "rss")])
    assert topics[0].area == "family"


def test_exclude_published_by_title(tmp_path):
    art = tmp_path / "articles" / "khul-egypt"
    art.mkdir(parents=True)
    (art / "index.html").write_text("<h1>الخلع في القانون المصري</h1>", encoding="utf-8")
    topics = filtering.group([cand("الخلع في القانون المصري", "gsc"),
                              cand("عقوبة الشيك بدون رصيد", "gsc")])
    allowed, blocked = filtering.exclude_published(topics, str(tmp_path / "articles"), [])
    assert [t.title_ar for t in allowed] == ["عقوبة الشيك بدون رصيد"]
    assert "khul-egypt" in blocked[0].signals["blocked_reason"]


def test_exclude_recent_topic_log_titles(tmp_path):
    topics = filtering.group([cand("مدة الاستئناف في الأحكام المدنية", "gsc")])
    allowed, blocked = filtering.exclude_published(
        topics, str(tmp_path / "articles"), [],
        recent_titles=["مدة الاستئناف في الاحكام المدنيه"])
    assert not allowed and blocked


def test_pre_score_rewards_multiple_sources_and_new_law():
    a = filtering.group([cand("عقوبة الشيك", "gsc"), cand("عقوبة الشيك", "rss")])[0]
    b = filtering.group([cand("حضانة الأولاد", "rss")])[0]
    c = filtering.group([cand("قانون العمل الجديد", "rss", is_new_law=True)])[0]
    assert filtering.pre_score(a) > filtering.pre_score(b)
    assert filtering.pre_score(c) > filtering.pre_score(b)


DISTINCT = [
    "عقوبة الشيك بدون رصيد", "حضانة الأولاد بعد الطلاق", "مدة الاستئناف",
    "عقد الإيجار التجاري", "الفصل التعسفي", "إيصال الأمانة", "السب والقذف",
    "التوكيل العام", "قانون العمل الجديد", "ضريبة العقارات", "التأمين على الحياة",
    "التحكيم التجاري", "الشركة ذات المسؤولية المحدودة", "العلامة التجارية",
    "الابتزاز الإلكتروني", "الميراث والوصية", "نفقة الزوجة", "الخلع",
    "الطلاق للضرر", "بيع العقار بالتقسيط", "الرهن العقاري", "التقادم المسقط",
    "صحيفة الدعوى", "رسوم المحاكم", "الصلح الجنائي", "الغرامة التأخيرية",
    "السجل التجاري", "البطاقة الضريبية", "التأمينات الاجتماعية", "معاش التقاعد",
    "عقد العمل محدد المدة", "الإجازة السنوية", "إنهاء خدمة الموظف",
    "التعويض عن الضرر", "المسؤولية التقصيرية", "الإثراء بلا سبب", "فسخ العقد",
    "بطلان عقد البيع", "التمكين من العين المؤجرة", "الشهر العقاري",
    "الحجز على المرتب", "الأمر الجنائي", "التنازل عن القضية", "كفالة المتهم",
    "الحبس الاحتياطي", "التحقيق مع المتهم", "تفتيش المنزل", "شكوى النيابة",
    "استئناف الحكم الجنائي", "الطعن بالنقض", "تصحيح الحكم", "دعوى الإثبات",
    "إعلان الوراثة", "حصر الإرث", "الوصية الواجبة", "الحق في الرؤية",
    "الوصاية على القاصر", "تقدير النفقة", "متعة المطلقة", "نفقة العدة",
]


def test_apply_all_caps_and_reports(tmp_path):
    cands = [cand(t, "rss") for t in DISTINCT]
    cfg = {"max_candidates_for_scoring": 40}
    topics, stats = filtering.apply_all(cands, cfg, None, str(tmp_path), [])
    assert len(topics) == 40
    assert stats["groups"] == 60
