"""نصوص تليجرام — عربي قصير، وكل رسالة ليها أزرار مربوطة بتاريخ اليوم."""
import datetime

WEEKDAYS = {0: "الاثنين", 1: "الثلاثاء", 2: "الأربعاء", 3: "الخميس",
            4: "الجمعة", 5: "السبت", 6: "الأحد"}
AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def ar_num(n):
    return "".join(AR_DIGITS[int(c)] if c.isdigit() else c for c in str(n))


def ar_date(day):
    if isinstance(day, str):
        day = datetime.date.fromisoformat(day)
    return "%s %s" % (WEEKDAYS.get(day.weekday(), ""), ar_num(day.day))


def _line(prop, idx):
    marks = []
    marks.append("%s) %s" % (ar_num(idx), prop.get("topic")))
    head = "الدرجة: %s | %s" % (ar_num(round(float(prop.get("score") or 0), 1)),
                                "ترند/قانون جديد" if prop.get("bucket") == "trending" else "دائم")
    if prop.get("facts_status") == "ok":
        facts = "✅ فيه وقائع موثقة وحديثة"
    else:
        facts = "⚠️ ناقص وقائع: %s" % (prop.get("facts_reason") or "مش واضح")
    why = (prop.get("reasons") or {}).get("why") or ""
    angle = prop.get("angle") or ""
    parts = [marks[0], head, facts]
    if why:
        parts.append("ليه: %s" % why)
    if angle:
        parts.append("الزاوية المقترحة: %s" % angle)
    return "\n".join(parts)


def proposals_message(props, run_date, header=None):
    day = ar_date(run_date)
    head = header or "🗓️ اقتراحات موضوع %s" % day
    body = [head, ""]
    for i, p in enumerate(props, 1):
        body.append(_line(p, i))
        body.append("")
    body.append("اختار من الأزرار. لو مفيش رد: الخط هيختار أعلى موضوع عليه ✅.")
    return "\n".join(body).strip()


def keyboard(props, run_date, more=True, skip=True):
    rows = []
    row = []
    for i, p in enumerate(props, 1):
        row.append({"text": ar_num(i), "callback_data": "d:%s:%d" % (run_date, int(p.get("rank") or i))})
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    tail = []
    if more:
        tail.append({"text": "غيّرهم", "callback_data": "x:more:%s" % run_date})
    if skip:
        tail.append({"text": "تخطي النهاردة", "callback_data": "x:skip:%s" % run_date})
    if tail:
        rows.append(tail)
    return rows


def whatsapp_message(props, run_date, header=None):
    """نسخة واتساب: نفس المحتوى من غير أزرار، وتعليمات مكتوبة."""
    day = ar_date(run_date)
    head = header or "🗓️ اقتراحات موضوع %s" % day
    body = [head, ""]
    for i, p in enumerate(props, 1):
        body.append(_line(p, i))
        body.append("")
    body.append("ابعت رقم: ١ أو ٢ أو ٣ — أو «غيّرهم» تشوف غيرهم — أو «تخطي النهاردة».")
    body.append("لو مفيش رد لحد ٦:٣٠، الخط هيختار أعلى موضوع عليه ✅ لوحده.")
    return "\n".join(body).strip()


def weekly_message(props, start_date):
    body = ["🗓️ خطة الأسبوع من %s" % ar_date(start_date), ""]
    for i, p in enumerate(props, 1):
        mark = "✅" if p.get("facts_status") == "ok" else "⚠️"
        body.append("%s) %s %s — %s" % (ar_num(i), mark, p.get("topic"),
                                        ar_date(p.get("plan_date"))))
    body.append("")
    body.append("ابعت أرقام الأيام اللي توافق عليها (مثال: ١،٣،٥). الأيام اللي مش هتوافق عليها بتتاخد تلقائي.")
    return "\n".join(body)


def help_text():
    return ("ابعت رقم من الأزرار، أو «غيّرهم» تشوف اقتراحات تانية، أو «تخطي النهاردة».\n"
            "لو عندك موضوع بنفسك ابعته نص عادي، وهيمر على نفس الفلترة وبوابة الوقائع.")


def needs_facts_text(title, reason):
    return ("⚠️ «%s» مينفعش يتكتب دلوقتي.\nالسبب: %s\n"
            "اتسجل في needs_facts. ابعت موضوع تاني، أو اختار من الاقتراحات." % (title, reason))
