"""قائمة الاستبعاد: كل نوع بيتقفل، والموضوع العادي بيعدي."""
import pytest

from discovery.blocklist import Blocklist


@pytest.fixture(scope="module")
def bl():
    return Blocklist.load()


@pytest.mark.parametrize("title,expected", [
    ("محمد صلاح يفتتح ملعب جديد", "اسم شخص"),
    ("قضية رقم 4471 لسنة 2026 أمام محكمة الجنايات", "قضية منظورة"),
    ("جثة داخل شقة في الفيوم", "ترند جريمة"),
    ("حزب جديد يعلن برنامجه", "سياسة حزبية"),
    ("زوجي بيمتنع عن النفقة أعمل إيه", "طلب نصيحة لحالة فردية"),
])
def test_blocked_categories(bl, title, expected):
    blocked, why = bl.check(title)
    assert blocked is True
    assert expected in why


@pytest.mark.parametrize("title", [
    "عقوبة الشيك بدون رصيد في القانون المصري",
    "مدة الاستئناف في الأحكام المدنية",
    "إجراءات رفع دعوى تعويض",
])
def test_allowed_topics(bl, title):
    blocked, why = bl.check(title)
    assert blocked is False, why


@pytest.mark.parametrize("title,blocked", [
    ("عقوبة الشيك بدون رصيد في القانون الأردني", True),
    ("الذكاء الاصطناعي أمام محكمة العدل الأوروبية", True),
    ("قانون العمل المصري الجديد وعقود العمل", False),
    ("تعديل قانون الشركات في مصر", False),
])
def test_egyptian_law_only(bl, title, blocked):
    assert bl.check(title)[0] is blocked


def test_empty_title_blocked(bl):
    assert bl.check("")[0] is True


def test_apply_marks_reason(bl):
    from discovery.models import Topic
    topics = [Topic(key="a", title_ar="زوجي بيمتنع", area="family", sources=["x"]),
              Topic(key="b", title_ar="عقوبة الشيك", area="commercial", sources=["x"])]
    allowed, blocked = bl.apply(topics)
    assert [t.title_ar for t in allowed] == ["عقوبة الشيك"]
    assert blocked[0].signals["blocked_reason"].startswith("طلب نصيحة")
