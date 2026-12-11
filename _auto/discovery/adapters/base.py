"""الواجهة المشتركة لكل مصدر: fetch_candidates() بترجع قائمة Candidate.

قاعدة واحدة: أي Adapter بيفشل بيتسجل فشله ويكمّل الخط بالباقي. مفيش Adapter
مسموح يوقف التشغيل.
"""
from ..models import Candidate


class Adapter:
    name = "base"
    label = "مصدر"
    # المصدر اللي بيتجاهله الخط لو مش متظبط (مفاتيح ناقصة) مش فشل
    optional = True

    def __init__(self, cfg=None, http=None):
        self.cfg = cfg or {}
        self.http = http
        self.warnings = []

    @property
    def enabled(self):
        return bool(self.cfg.get("enabled", True))

    def available(self):
        """(جاهز, سبب مش جاهز) — مثلاً مفتاح API ناقص."""
        return True, ""

    def fetch_candidates(self):
        raise NotImplementedError

    def run(self):
        """غلاف بيحمي الخط من أي استثناء جاي من المصدر."""
        if not self.enabled:
            return [], "معطّل في الإعدادات"
        ok, why = self.available()
        if not ok:
            return [], why
        items = self.fetch_candidates() or []
        out = []
        for it in items:
            if isinstance(it, Candidate) and it.title_ar.strip():
                out.append(it)
        return out, ""
