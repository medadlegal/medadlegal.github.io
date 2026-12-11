"""قسم «اكتشاف الموضوع» في التقرير اليومي."""
from . import areas as areas_mod


def _fmt_sources(rows):
    lines = []
    for row in rows:
        name = row.get("label") or row.get("source")
        if row.get("ok"):
            lines.append("- %s: %d مرشح" % (name, row.get("count") or 0))
        else:
            lines.append("- %s: فشل (%s)" % (name, row.get("error") or "سبب غير معروف"))
    return lines


def section(result):
    out = ["## اكتشاف الموضوع", ""]
    out.append("### المرشحين")
    out.extend(_fmt_sources(result.sources) or ["- مفيش مصادر اشتغلت"])
    out.append("")
    out.append("- إجمالي المرشحين الخام: %d" % result.candidates_total)
    out.append("- بعد الدمج والترشيح: %d" % result.after_filter)
    out.append("- دخلوا التقييم: %d" % result.scored)
    out.append("")
    if result.chosen:
        c = result.chosen
        out.append("### الموضوع المختار")
        out.append("- %s" % c.get("title_ar"))
        out.append("- المجال: %s" % areas_mod.AREA_LABELS.get(c.get("area"), c.get("area") or "غير محدد"))
        out.append("- الـ slug: %s" % c.get("slug"))
        out.append("- التصنيف: %s" % ("ترند/قانون جديد" if c.get("bucket") == "trending" else "دائم"))
        scores = c.get("scores") or {}
        if scores:
            out.append("- الدرجات: demand %s / gap %s / freshness %s / lead_value %s — النهائي %s"
                       % (scores.get("demand"), scores.get("gap"), scores.get("freshness"),
                          scores.get("lead_value"), c.get("score")))
        out.append("- المصادر: %s" % (" + ".join(c.get("sources") or []) or "غير معروف"))
        out.append("- الوقائع المستخدمة: %s" % (", ".join(c.get("facts_ids") or []) or "مفيش"))
    elif result.reason:
        out.append("### مفيش نشر النهاردة")
        out.append("- السبب: %s" % result.reason)
    if result.needs_facts:
        out.append("")
        out.append("### محتاج وقائع (needs_facts)")
        for row in result.needs_facts:
            out.append("- %s — درجة %s — %s" % (row.get("topic"), row.get("score"), row.get("reason")))
    if result.warnings:
        out.append("")
        out.append("### ملاحظات")
        for w in result.warnings:
            out.append("- %s" % w)
    out.append("")
    out.append("- طلبات Gemini المستهلكة في الاكتشاف: %d" % result.gemini_requests)
    return "\n".join(out)
