"""المرحلة كاملة: جمع ← تنقية ← تقييم بطلب واحد ← بوابة وقائع ← سجل.

الاستخدام من الخط:
    from discovery import discover
    topic, result = discover(cfg, facts)
الاستخدام من وضع الموافقة (أعلى ١٠ من غير اختيار):
    topics, result = collect_and_rank(cfg, facts)
الاستخدام للتجربة (من غير أي شبكة ولا موديل):
    discover(cfg, facts, adapters=[...], llm=FakeLlm(), store=Store(...))
"""
import datetime
import os
import sys

_AUTO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _AUTO_DIR not in sys.path:
    sys.path.insert(0, _AUTO_DIR)

import killswitch  # noqa: E402
import quota as quota_mod  # noqa: E402

from . import facts_gate, filtering, scoring  # noqa: E402
from .adapters import registry  # noqa: E402
from .models import DiscoveryResult  # noqa: E402
from .slug import make_slug  # noqa: E402
from .store import Store  # noqa: E402


class DiscoveryError(Exception):
    pass


def _bucket_plan(today, mix):
    """توزيع ٧٠/٣٠ بترتيب أيام ثابت — ٧ أيام من كل ١٠ دائم."""
    trending_share = float(mix.get("trending", 0.3))
    slots = int(round(trending_share * 10)) or 1
    first = "trending" if (today.toordinal() % 10) < slots else "evergreen"
    second = "evergreen" if first == "trending" else "trending"
    return first, second


def _collect(adapters, log):
    candidates, rows = [], []
    for adapter in adapters:
        label = adapter.label
        try:
            items, why = adapter.run()
        except Exception as e:  # أي Adapter بيفشل ما يوقفش الخط
            items, why = [], "%s: %s" % (type(e).__name__, e)
        if why and not items:
            rows.append({"source": adapter.name, "label": label, "ok": False, "error": why})
            log("[discovery] %s: %s" % (label, why))
        else:
            rows.append({"source": adapter.name, "label": label, "ok": True, "count": len(items)})
            log("[discovery] %s: %d مرشح" % (label, len(items)))
        for w in getattr(adapter, "warnings", [])[:3]:
            rows.append({"source": adapter.name, "label": "%s (تحذير)" % label,
                         "ok": False, "error": w})
        candidates.extend(items)
    return candidates, rows


def _as_topic(topic, matched_facts):
    """شكل الموضوع اللي الخط بيكمّل بيه — نفس شكل مواضيع config.json وزيادة."""
    return {
        "slug": make_slug(topic.title_ar),
        "area": topic.area,
        "angle": (topic.signals or {}).get("angle") or topic.title_ar,
        "title_ar": topic.title_ar,
        "bucket": topic.bucket,
        "scores": topic.scores,
        "score": topic.final_score,
        "sources": topic.sources,
        "facts_ids": [f.get("id") for f in matched_facts],
        "signals": topic.signals,
    }


def _paths(cfg):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    root = os.path.dirname(here)
    return here, root


def collect_and_rank(cfg, facts, *, today=None, adapters=None, llm=None, store=None,
                     quota=None, articles_dir=None, published_slugs=None,
                     blocklist_path=None, log=print):
    """المراحل ١–٣ بس: جمع، تنقية، تقييم. بيرجع (topics مرتبة, DiscoveryResult)."""
    dcfg = dict(cfg.get("discovery") or {})
    today = today or datetime.date.today()
    if isinstance(today, str):
        today = datetime.date.fromisoformat(today)
    quota = quota or quota_mod
    here, root = _paths(cfg)
    articles_dir = articles_dir or os.path.join(root, "articles")
    blocklist_path = blocklist_path or os.path.join(here, "discovery", "blocklist.json")

    result = DiscoveryResult()
    killswitch.guard("اكتشاف الموضوع")
    if not dcfg.get("enabled", True):
        raise DiscoveryError("اكتشاف الموضوع معطّل في config.json (discovery.enabled = false)")

    need = int((dcfg.get("quota") or {}).get("min_remaining_for_scoring", 4))
    left = quota.remaining()
    if left < need:
        raise DiscoveryError(
            "مؤجل — متبقي %d طلب Gemini والاكتشاف محتاج %d على الأقل. مفيش اختيار موضوع النهاردة."
            % (left, need))

    store = store or Store(log=log)
    if llm is None:
        import llm as llm_mod  # الاتصال الحقيقي بـ Gemini
        llm = llm_mod
    if adapters is None:
        from . import net as net_mod
        adapters = registry.build(dcfg, net_mod, today)
    candidates, source_rows = _collect(adapters, log)
    result.sources = source_rows
    result.candidates_total = len(candidates)
    if not candidates:
        result.reason = "مفيش ولا مرشح من أي مصدر النهاردة"
        return [], result

    recent_titles = sorted(store.recent_topic_titles(
        int(dcfg.get("freshness_window_days", 30)), today))
    topics, stats = filtering.apply_all(
        candidates, dcfg, today, articles_dir, published_slugs or [],
        blocklist_path=blocklist_path, recent_titles=recent_titles)
    result.after_filter = len(topics)
    result.warnings.append(
        "مستبعد بقائمة المنع: %d، ومستبعد لمنع التكرار: %d"
        % (stats["blocked_blocklist_count"], stats["blocked_published_count"]))
    if not topics:
        result.reason = "كل المرشحين اترفضوا (قائمة منع أو تكرار)"
        return [], result

    before = quota.used()
    scoring_cfg = dict(dcfg)
    scoring_cfg["_model"] = (cfg.get("models") or {}).get("text")
    try:
        attempts = scoring.score_topics(topics, scoring_cfg, today, llm, log=log)
    except scoring.ScoringError as e:
        result.gemini_requests = max(2, quota.used() - before)
        raise DiscoveryError("تقييم الموضوعات فشل: %s" % e)
    # الطلبات المستهلكة = عدد المحاولات (ولو عدّاد الحصة سجّل أكتر، ناخد الأكبر)
    result.gemini_requests = max(attempts, quota.used() - before)
    result.scored = len(topics)
    for t in topics:
        t.bucket = scoring.bucket_of(t)
    topics.sort(key=lambda t: (-t.final_score, t.title_ar))
    if store.errors:
        result.warnings.extend(store.errors[:3])
    return topics, result


def discover(cfg, facts, *, today=None, adapters=None, llm=None, store=None,
             quota=None, articles_dir=None, published_slugs=None, blocklist_path=None,
             log=print):
    """بيرجع (topic أو None, DiscoveryResult)."""
    dcfg = dict(cfg.get("discovery") or {})
    today = today or datetime.date.today()
    if isinstance(today, str):
        today = datetime.date.fromisoformat(today)
    store = store or Store(log=log)
    topics, result = collect_and_rank(
        cfg, facts, today=today, adapters=adapters, llm=llm, store=store,
        quota=quota, articles_dir=articles_dir, published_slugs=published_slugs,
        blocklist_path=blocklist_path, log=log)
    if not topics:
        return None, result

    first, second = _bucket_plan(today, dcfg.get("mix") or {})
    ordered = [t for t in topics if t.bucket == first] + \
              [t for t in topics if t.bucket == second]
    max_age = int(dcfg.get("facts_max_age_months", 12))
    attempts_limit = int(dcfg.get("max_fact_attempts", 5))
    needs_rows = []

    for attempt, topic in enumerate(ordered[:attempts_limit], 1):
        ok, matched, why = facts_gate.find_facts(topic.title_ar, topic.area, facts,
                                                 max_age, today)
        if not ok:
            row = {"topic": topic.title_ar, "area": topic.area, "score": topic.final_score,
                   "reason": why, "sources": topic.sources}
            needs_rows.append(row)
            store.record_needs_facts(row)
            log("[discovery] محاولة %d: %s — %s" % (attempt, topic.title_ar, why))
            continue

        if not topic.area and matched:
            topic.area = matched[0].get("area")
        chosen = _as_topic(topic, matched)
        store.record_topic({"topic": topic.title_ar, "slug": chosen["slug"], "area": topic.area,
                            "score": topic.final_score, "scores": topic.scores,
                            "sources": topic.sources, "bucket": topic.bucket,
                            "status": "chosen", "chosen_by": "auto"})
        result.chosen = chosen
        result.needs_facts = needs_rows
        if store.errors:
            result.warnings.extend(store.errors[:3])
        return chosen, result

    result.needs_facts = needs_rows
    result.reason = ("كل المواضيع المرشحة (%d) ملهاش وقائع موثقة حديثة — مفيش نشر النهاردة. "
                     "أقل موضوع محتاج ورقة وقائع في facts.json." % len(needs_rows))
    if store.errors:
        result.warnings.extend(store.errors[:3])
    return None, result
