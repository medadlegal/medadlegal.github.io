"""Google Trends — معطّل بقصد.

الـ API الرسمي لسه alpha بالتقديم، ومكتبات الـ scraping بتخالف شروط الاستخدام.
الـ Adapter موجود فاضي عشان لو اتفتح رسميًا يبقى التوصيل سطر واحد.
"""
from .base import Adapter


class TrendsAdapter(Adapter):
    name = "trends"
    label = "Google Trends (معطّل)"

    @property
    def enabled(self):
        return False

    def available(self):
        return False, "معطّل: مفيش API رسمي متاح، والـ scraping ممنوع"

    def fetch_candidates(self):
        return []
