"""نماذج البيانات اللي بتتنقل بين مراحل الاكتشاف."""
from dataclasses import dataclass, field


@dataclass
class Candidate:
    """مرشح خام جاي من مصدر واحد، قبل أي دمج أو ترشيح."""

    title_ar: str
    source: str
    area: str | None = None
    url: str | None = None
    rank: int | None = None
    published_at: str | None = None
    is_new_law: bool = False
    signals: dict = field(default_factory=dict)

    def as_dict(self):
        return {
            "title_ar": self.title_ar,
            "source": self.source,
            "area": self.area,
            "url": self.url,
            "rank": self.rank,
            "published_at": self.published_at,
            "is_new_law": self.is_new_law,
            "signals": dict(self.signals),
        }


@dataclass
class Topic:
    """مجموعة مرشحين متشابهين بعد الدمج — دي الوحدة اللي بتتقيّم."""

    key: str
    title_ar: str
    area: str | None
    sources: list
    signals: dict = field(default_factory=dict)
    is_new_law: bool = False
    is_seasonal: bool = False
    url: str | None = None
    pre_score: float = 0.0
    members: int = 1
    scores: dict = field(default_factory=dict)
    final_score: float = 0.0
    bucket: str = "evergreen"

    def as_dict(self):
        return {
            "key": self.key,
            "title_ar": self.title_ar,
            "area": self.area,
            "sources": list(self.sources),
            "signals": dict(self.signals),
            "is_new_law": self.is_new_law,
            "is_seasonal": self.is_seasonal,
            "url": self.url,
            "pre_score": round(self.pre_score, 3),
            "members": self.members,
            "scores": dict(self.scores),
            "final_score": round(self.final_score, 3),
            "bucket": self.bucket,
        }


@dataclass
class DiscoveryResult:
    """نتيجة مرحلة الاكتشاف كاملة — اللي بيقراها الخط والتقرير."""

    chosen: dict | None = None
    reason: str = ""
    sources: list = field(default_factory=list)
    needs_facts: list = field(default_factory=list)
    candidates_total: int = 0
    after_filter: int = 0
    scored: int = 0
    gemini_requests: int = 0
    warnings: list = field(default_factory=list)

    @property
    def ok(self):
        return bool(self.chosen)
