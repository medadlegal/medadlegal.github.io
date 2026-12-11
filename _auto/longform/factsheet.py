"""ورقة الوقائع: المصدر الوحيد لأي رقم أو مدة أو مادة في الفيديو.

الورقة بتتحمّل من _auto/facts.json (مكتبة الوقائع في الريبو) أو من ملف وقائع
جزئي لمجموعة ids محددة. أي واقعة ناقصة الحقول بترفض من الأول.
"""
import datetime
import json
import os

REQUIRED = ("id", "topic", "article", "law", "text", "source", "source_url", "source_date")

# الوقائع اللي حالتها كده ممنوعة في الفيديو: حكم قديم/ملغي/تاريخي مش نافذ.
DEFAULT_EXCLUDE_STATUS = ("ملغى", "ملغي", "تاريخي", "منسوخ", "يحتاج تحقق",
                          "repealed", "historical")


def _norm(text):
    return " ".join(str(text or "").replace("أ", "ا").replace("إ", "ا").replace("ة", "ه").split())


class FactSheetError(SystemExit):
    pass


class FactSheet:
    def __init__(self, facts, rules=None):
        """rules: {"exclude_status": [...], "require_usable": true} — من video_config.json."""
        rules = rules or {}
        exclude = {_norm(s) for s in (rules.get("exclude_status") or DEFAULT_EXCLUDE_STATUS)}
        require_usable = rules.get("require_usable", True)
        self.excluded = []
        kept = []
        for fact in facts:
            if require_usable and fact.get("usable") is False:
                self.excluded.append((fact.get("id"), "usable=false"))
                continue
            status = str(fact.get("status") or "").strip()
            norm_status = _norm(status)
            # المطابقة بالاحتواء: الحالات في المكتبة مركبة زي «ملغى بحكم دستوري»
            # و«تاريخي — حل محله قانون 164 لسنة 2025».
            if norm_status and any(word and word in norm_status for word in exclude):
                self.excluded.append((fact.get("id"), status))
                continue
            kept.append(fact)
        self.facts = kept
        if not self.facts:
            raise FactSheetError("مفيش وقائع صالحة — كل الوقائع ملغاة أو غير قابلة للاستخدام.")

    # ---------- تحميل ----------
    @classmethod
    def load(cls, path, ids=None, area=None, rules=None):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        facts = data["facts"] if isinstance(data, dict) else data
        if ids:
            wanted = [i.strip() for i in ids if i.strip()]
            by_id = {x.get("id"): x for x in facts}
            missing = [i for i in wanted if i not in by_id]
            if missing:
                raise FactSheetError("وقائع مش موجودة في المكتبة: %s" % ", ".join(missing))
            facts = [by_id[i] for i in wanted]
        if area:
            facts = [x for x in facts if x.get("area") == area]
        sheet = cls(facts, rules=rules)
        if ids:
            blocked = {fid: why for fid, why in sheet.excluded if fid in ids}
            if blocked:
                raise FactSheetError("وقائع ممنوعة (حالتها مش نافذة): %s" % blocked)
        sheet.validate()
        return sheet

    def validate(self):
        problems = []
        for fact in self.facts:
            for field in REQUIRED:
                if not str(fact.get(field) or "").strip():
                    problems.append("%s: حقل %s ناقص" % (fact.get("id", "?"), field))
        if problems:
            raise FactSheetError("وقائع ناقصة: " + " | ".join(problems))
        return True

    # ---------- حقول ----------
    def by_id(self, fid):
        for fact in self.facts:
            if fact["id"] == fid:
                return fact
        return None

    @property
    def ids(self):
        return [f["id"] for f in self.facts]

    def as_of(self):
        """آخر تاريخ مراجعة في الورقة — بيتكتب على الشاشة وبالصوت."""
        dates = []
        for fact in self.facts:
            for key in ("last_reviewed", "source_date"):
                v = str(fact.get(key) or "")
                if len(v) >= 10:
                    dates.append(v[:10])
        return max(dates) if dates else datetime.date.today().isoformat()

    def article_map(self):
        """{fact_id: رقم المادة كما هو مكتوب في الواقعة}"""
        return {f["id"]: str(f.get("article")) for f in self.facts}

    def statuses(self):
        return {f["id"]: str(f.get("status") or "غير محدد") for f in self.facts}

    def law_names(self):
        return {str(f.get("law")) for f in self.facts if f.get("law")}

    def number_source_text(self):
        """كل النص اللي الأرقام المسموحة بتتاخد منه."""
        parts = []
        for fact in self.facts:
            for key in ("article", "law_no", "law_year", "law", "text", "topic",
                        "source", "source_date", "last_reviewed", "last_amendment", "cross_check"):
                v = fact.get(key)
                if v:
                    parts.append(str(v))
        return "\n".join(parts)

    def block(self):
        """نص الوقائع اللي بيتحط في البرومبت — بالمصدر والتاريخ."""
        lines = []
        for fact in self.facts:
            lines.append("- id: %s" % fact["id"])
            lines.append("  المادة: %s — %s" % (fact.get("article"), fact.get("law")))
            lines.append("  الموضوع: %s" % fact.get("topic"))
            lines.append("  النص: %s" % fact.get("text"))
            lines.append("  المصدر: %s (%s) — %s" % (fact.get("source"), fact.get("source_date"),
                                                     fact.get("source_url")))
            lines.append("")
        return "\n".join(lines)
