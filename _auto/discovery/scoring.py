"""التقييم: طلب Gemini واحد على أعلى ٤٠ مرشح، ودرجة نهائية بأوزان ثابتة."""
import json
import os

DEFAULT_WEIGHTS = {"demand": 0.35, "gap": 0.25, "freshness": 0.2, "lead_value": 0.2}
KEYS = ("demand", "gap", "freshness", "lead_value")
PROMPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "prompts", "10-discovery-scoring.md")


class ScoringError(Exception):
    pass


def load_prompt(path=None):
    with open(path or PROMPT, encoding="utf-8") as f:
        return f.read()


def build_prompt(topics, today, template=None):
    tpl = template if template is not None else load_prompt()
    lines = []
    for i, t in enumerate(topics, 1):
        bits = ["%d) %s" % (i, t.title_ar)]
        bits.append("المجال: %s" % (t.area or "غير محدد"))
        bits.append("المصادر: %s" % (" + ".join(t.sources) or "غير معروف"))
        if t.is_new_law:
            bits.append("إشارة: قانون جديد أو تعديل")
        if t.is_seasonal:
            bits.append("إشارة: موسمه الآن")
        sig = t.signals or {}
        if sig.get("impressions"):
            bits.append("ظهور: %s ونقر: %s" % (sig.get("impressions"), sig.get("ctr")))
        if sig.get("feed"):
            bits.append("مصدر الخبر: %s" % sig["feed"])
        lines.append(" | ".join(bits))
    return tpl.replace("{{TODAY}}", str(today)).replace("{{CANDIDATES}}", "\n".join(lines))


def parse_scores(raw, expected):
    """تحقق من الشكل: قايمة فيها رقم البند وأربع درجات من 0 لـ 10."""
    if isinstance(raw, dict):
        raw = raw.get("scores") or raw.get("results") or []
    if not isinstance(raw, list) or not raw:
        raise ScoringError("الرد مش قايمة درجات")
    out = {}
    for item in raw:
        if not isinstance(item, dict):
            continue
        try:
            i = int(item.get("i") or item.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if i < 1 or i > expected:
            continue
        row = {}
        for k in KEYS:
            try:
                v = float(item.get(k))
            except (TypeError, ValueError):
                v = None
            if v is None:
                raise ScoringError("درجة ناقصة (%s) في البند %d" % (k, i))
            row[k] = max(0.0, min(10.0, v))
        angle = item.get("angle")
        row["angle"] = str(angle).strip()[:140] if angle else ""
        out[i] = row
    if not out:
        raise ScoringError("مفيش ولا درجة صالحة في الرد")
    return out


def final_scores(scores, weights=None):
    w = weights or DEFAULT_WEIGHTS
    total_w = sum(w.values()) or 1.0
    return round(sum(scores.get(k, 0.0) * w.get(k, 0.0) for k in KEYS) / total_w, 3)


def score_topics(topics, cfg, today, llm, log=print):
    """طلب واحد (+ محاولة واحدة لو الـ JSON فسد). بيرجع عدد الطلبات المستهلكة."""
    weights = (cfg.get("weights") or DEFAULT_WEIGHTS)
    prompt = build_prompt(topics, today)
    attempts = 0
    last = None
    while attempts < 2:
        attempts += 1
        try:
            raw = llm.generate_json(prompt, cfg["_model"], temperature=0.2)
            parsed = parse_scores(raw, len(topics))
        except ScoringError as e:
            last = e
            log("[discovery] التقييم رجع JSON غير صالح (محاولة %d): %s" % (attempts, e))
            continue
        for i, t in enumerate(topics, 1):
            row = parsed.get(i) or {}
            t.scores = {k: row[k] for k in KEYS if k in row}
            if row.get("angle"):
                t.signals["angle"] = row["angle"]
            t.final_score = final_scores(t.scores, weights) if t.scores else 0.0
        return attempts
    raise ScoringError("التقييم فشل بعد محاولتين: %s" % last)


def bucket_of(topic):
    """ترند/قانون جديد مقابل دائم."""
    if topic.is_new_law or topic.is_seasonal:
        return "trending"
    return "evergreen"
