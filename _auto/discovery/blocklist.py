"""تطبيق قائمة الاستبعاد على المرشحين — قبل أي تقييم."""
import json
import os
import re

from .normalize import contains_phrase, normalize

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blocklist.json")


def _mentions(title, phrase):
    """ذكر الدولة بأي صيغة: «الأردن» أو «الأردني»."""
    hay = normalize(title).split()
    needle = normalize(phrase).split()
    if not needle:
        return False
    if len(needle) > 1:
        return contains_phrase(title, phrase)
    key = needle[0]
    return any(tok == key or tok.startswith(key) for tok in hay)


class Blocklist:
    def __init__(self, data):
        data = data or {}
        self.people = [x for x in data.get("people_names") or [] if x]
        self.cases = [x for x in data.get("pending_cases") or [] if x]
        self.crime = [x for x in data.get("crime_trends") or [] if x]
        self.politics = [x for x in data.get("party_politics") or [] if x]
        self.advice = [x for x in data.get("individual_advice") or [] if x]
        self.keywords = [x for x in data.get("blocked_keywords") or [] if x]
        self.other_jurisdictions = [x for x in data.get("other_jurisdictions") or [] if x]
        self.patterns = []
        for p in data.get("patterns") or []:
            try:
                self.patterns.append((p, re.compile(p)))
            except re.error:
                continue

    @classmethod
    def load(cls, path=None):
        path = path or DEFAULT_PATH
        if not os.path.isfile(path):
            return cls({})
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def check(self, title):
        """بيرجع (blocked, reason). reason عربي قصير للتقارير."""
        if not title or not title.strip():
            return True, "عنوان فاضي"
        for label, items in (("اسم شخص", self.people), ("قضية منظورة", self.cases),
                             ("ترند جريمة", self.crime), ("سياسة حزبية", self.politics),
                             ("طلب نصيحة لحالة فردية", self.advice),
                             ("كلمة محظورة", self.keywords)):
            for phrase in items:
                if contains_phrase(title, phrase):
                    return True, "%s: %s" % (label, phrase)
        # القانون المصري بس: عنوان عن قانون دولة تانية ومفيهوش «مصر» بيتبعد
        norm = normalize(title)
        if " مصر " not in (" %s " % norm) and " المصري " not in (" %s " % norm):
            for country in self.other_jurisdictions:
                if _mentions(title, country):
                    return True, "قانون غير مصري: %s" % country
        for raw, rx in self.patterns:
            if rx.search(norm):
                return True, "نمط مستبعد: %s" % raw
        return False, ""

    def apply(self, topics):
        """بيرجع (مسموح, مستبعد) — المستبعد فيه سبب الاستبعاد في signals."""
        allowed, blocked = [], []
        for t in topics:
            bad, why = self.check(t.title_ar)
            if bad:
                t.signals["blocked_reason"] = why
                blocked.append(t)
            else:
                allowed.append(t)
        return allowed, blocked
