"""كتابة سكريبت الفيديو الطويل: طلب Gemini واحد، ورد JSON بمشاهد وأقسام.

السكريبت هو العقد بين المرحلة والبوابات: كل رقم فيه بيتقارن بورقة الوقائع.
"""
import json

from . import numbers

PROMPT = """# الدور

انت كاتب سكريبت ومخرج أفلام قصيرة لقناة «مِداد للمحاماة» (قناة ومكتب محاماة مصري).
بتكتب فيديو توعوي طويل أفقي (16:9) مدته من دقيقتين ونص لـ تلات دقايق ونص، للجمهور
العادي — المواطن المصري، مش المحامين. لهجة مصرية بسيطة، جمل قصيرة، بدون مصطلحات
من غير شرح.

# الموضوع

{{TOPIC}}

# الوقائع الموثقة — المصدر الوحيد لأي رقم أو مدة أو مادة أو اسم قانون

{{FACTS}}

**ممنوع** أي رقم مادة أو رقم قانون أو مدة أو تاريخ أو نسبة مش موجود حرفيًا في الوقائع.
**قاعدة المدد:** أي مدة تُكتب بالحروف زي ما هي في نص الواقعة بالحرف («خمسة عشر يومًا»،
«شهرين»)، وممنوع تكتبها أرقام. البوابة بترفض أي مدة مش مطابقة.
**قاعدة الأرقام المنطوقة:** أي رقم في `sentence` يُكتب بالحروف بالكامل
(«مية وخمسة وعشرين» مش «125»). الأرقام الرقمية مسموحة بس في `card.title` و`card.lines`.

# تاريخ الوقائع

آخر تحديث للوقائع: {{AS_OF}}. لازم يظهر في السكريبت:
- في الصوت، جوه قسم disclaimer: «{{VOICE_LINE}}»
- على الشاشة، جوه قسم disclaimer: «{{SCREEN_LINE}}»

# الهيكل المطلوب (بالترتيب، ومفيش قسم زيادة)

1. `hook` — بيت أو اتنين. سؤال أو معلومة مباشرة تخص الجمهور في أول ٥ ثواني.
2. `context` — بيت أو اتنين. إيه اللي حصل أو اتغير.
3. من {{MIN_POINTS}} لـ {{MAX_POINTS}} أقسام `point`، كل قسم فكرة واحدة، وكل قسم من
   {{MIN_BEATS}} لـ {{MAX_BEATS}} بيوت. كل بيت جملة واحدة (٧ لـ ١٤ كلمة).
4. قسم `steps` واحد بعنوان «اعمل إيه دلوقتي؟» وفيه {{MIN_STEPS}} لـ {{MAX_STEPS}} بيوت،
   كل بيت خطوة عملية قصيرة.
5. قسم `disclaimer` بيت واحد أو اتنين، فيه جملة المسؤولية والتاريخ.

إجمالي كلمات الصوت المطلوب: من {{MIN_WORDS}} لـ {{MAX_WORDS}} كلمة (المستهدف {{TARGET_WORDS}}).
قسم الخاتمة (الكارت الختامي) مش بتكتبه — الكود بيضيفه.

# قواعد الكارت

- كل بيت له `card` بيتعرض على الشاشة وقت الكلام. `card.title` عنوان قصير،
  و`card.lines` سطر أو اتنين للنص القانوني أو التفصيل.
- النص القانوني (نص المادة) بيتكتب على الشاشة بالحرف زي ما هو في الواقعة.
- `icon` من دول بس: scale, document, gavel, child, pen, lock, clock, warn.
- `tone` من دول بس: fact, dark, warn, fact step.
- `[[كلمة]]` تطلع ذهبي وقت نطقها، `[[[جملة]]]` تظليل. للكلمات المفتاحية بس.
- ممنوع أي ضمان نتيجة («هتكسب»، «أكيد»)، أو نصيحة لحالة فردية، أو اسم شخص حقيقي،
  أو قضية منظورة، أو كلمات «خبير» و«الأفضل».
- نبرة محايدة أو جمع («لو انت في موقف»، «اعرف»). ممنوع التأنيث المفرد أو التذكير المفرد.

# الرد

JSON واحد بس، بالشكل ده بالظبط:

```json
{
  "slug": "slug-الموضوع",
  "title": "عنوان الفيديو حتى ٧٠ حرف",
  "audience": "التصنيف القصير",
  "sections": [
    {
      "id": "hook",
      "kind": "hook",
      "heading": "عنوان القسم على الشاشة",
      "fact_ids": ["id-واقعة"],
      "beats": [
        {"sentence": "نص الكلام المنطوق", "card": {"tone": "dark", "hero": true, "icon": "document", "title": "العنوان الكبير"}}
      ]
    },
    {
      "id": "point-1",
      "kind": "point",
      "heading": "الفكرة",
      "fact_ids": ["id-واقعة"],
      "beats": [
        {"sentence": "...", "card": {"tone": "fact", "icon": "document", "title": "...", "lines": ["..."]}}
      ]
    }
  ],
  "thumb": {"title": "عنوان الصورة المصغرة كسؤال، ٥-٨ كلمات", "audience": "التصنيف"}
}
```
"""


SHORT_PROMPT = """# الدور

انت كاتب سكريبت لفيديو Short عمودي (9:16) لقناة «مِداد للمحاماة» (مكتب محاماة مصري).
الفيديو مستقل: ملخص كامل للموضوع من الوقائع نفسها، مش مقتطع من فيديو تاني.
مدته من ٩٠ لـ ١٢٠ ثانية، لهجة مصرية بسيطة، جمل قصيرة.

# الموضوع

{{TOPIC}}

# الوقائع الموثقة — المصدر الوحيد لأي رقم أو مدة أو مادة أو اسم قانون

{{FACTS}}

**ممنوع** أي رقم مادة أو رقم قانون أو مدة أو تاريخ أو نسبة مش موجود حرفيًا في الوقائع.
**قاعدة المدد:** أي مدة تُكتب بالحروف زي ما هي في نص الواقعة بالحرف.
**قاعدة الأرقام المنطوقة:** أي رقم في `sentence` يُكتب بالحروف بالكامل.

# تاريخ الوقائع

آخر تحديث للوقائع: {{AS_OF}}. لازم يظهر في السكريبت:
- في الصوت، جوه قسم disclaimer: «{{VOICE_LINE}}»
- على الشاشة، جوه قسم disclaimer: «{{SCREEN_LINE}}»

# الهيكل المطلوب (٤ لـ ٥ أقسام بس، ومفيش قسم زيادة)

1. `hook` — بيت واحد، سؤال مباشر يخص الجمهور.
2. من {{MIN_POINTS}} لـ {{MAX_POINTS}} أقسام `point`، كل قسم فكرة واحدة في بيت واحد
   أو اتنين، مختصرة.
3. قسم `steps` واحد، بيت واحد أو اتنين: خطوة عملية واحدة واضحة.
4. قسم `disclaimer` بيت واحد فيه جملة المسؤولية والتاريخ.

إجمالي كلمات الصوت: من {{MIN_WORDS}} لـ {{MAX_WORDS}} كلمة (المستهدف {{TARGET_WORDS}}).

# قواعد الكارت

- كل بيت له `card` بيتعرض على الشاشة وقت الكلام: `card.title` قصير، و`card.lines` سطر أو اتنين.
- `icon` من دول بس: scale, document, gavel, child, pen, lock, clock, warn.
- `tone` من دول بس: fact, dark, warn.
- `[[كلمة]]` تطلع ذهبي وقت نطقها. للكلمات المفتاحية بس.
- ممنوع أي ضمان نتيجة أو نصيحة لحالة فردية أو اسم شخص حقيقي أو كلمة «خبير».

# الرد

JSON واحد بس، بالشكل ده بالظبط، وكل قسم لازم يكون فيه `beats` وكل بيت فيه `sentence` و`card`:

```json
{
  "slug": "slug-الموضوع",
  "title": "عنوان الفيديو حتى ٧٠ حرف",
  "audience": "التصنيف القصير",
  "sections": [
    {"id": "hook", "kind": "hook", "heading": "عنوان القسم", "fact_ids": ["id-واقعة"],
     "beats": [{"sentence": "جملة منطوقة", "card": {"tone": "dark", "hero": true, "icon": "document", "title": "العنوان"}}]},
    {"id": "point-1", "kind": "point", "heading": "الفكرة", "fact_ids": ["id-واقعة"],
     "beats": [{"sentence": "جملة منطوقة", "card": {"tone": "fact", "icon": "document", "title": "العنوان", "lines": ["سطر"]}}]},
    {"id": "steps", "kind": "steps", "heading": "اعمل إيه دلوقتي؟", "fact_ids": ["id-واقعة"],
     "beats": [{"sentence": "خطوة عملية", "card": {"tone": "fact", "icon": "pen", "title": "الخطوة"}}]},
    {"id": "disclaimer", "kind": "disclaimer", "heading": "قبل ما تقرر", "fact_ids": ["id-واقعة"],
     "beats": [{"sentence": "جملة المسؤولية", "card": {"tone": "fact", "icon": "warn", "title": "تنبيه"}}]}
  ],
  "thumb": {"title": "عنوان الصورة المصغرة", "audience": "التصنيف"}
}
```
"""


class ScriptError(SystemExit):
    pass


def build_prompt(topic, sheet, cfg, kind="long"):
    as_of = sheet.as_of()
    spec = cfg["long"] if kind == "long" else cfg["short"]
    words = cfg["script"] if kind == "long" else cfg["short_script"]
    values = {
        "TOPIC": topic,
        "FACTS": sheet.block(),
        "AS_OF": as_of,
        "VOICE_LINE": cfg["as_of"]["voice_template"].format(
            as_of=as_of, as_of_words=numbers.date_words(as_of)),
        "SCREEN_LINE": cfg["as_of"]["screen_template"].format(
            as_of=as_of, as_of_words=numbers.date_words(as_of)),
        "MIN_POINTS": spec["min_points"],
        "MAX_POINTS": spec["max_points"],
        "MIN_BEATS": spec.get("beats_per_section_min", 1),
        "MAX_BEATS": spec.get("beats_per_section_max", 2),
        "MIN_STEPS": spec.get("min_steps", 1),
        "MAX_STEPS": spec.get("max_steps", 2),
        "MIN_WORDS": words["min_words"],
        "MAX_WORDS": words["max_words"],
        "TARGET_WORDS": words["target_words"],
    }
    prompt = PROMPT if kind == "long" else SHORT_PROMPT
    for key, value in values.items():
        prompt = prompt.replace("{{%s}}" % key, str(value))
    return prompt


KIND_BY_PREFIX = (("hook", "hook"), ("context", "context"), ("point", "point"),
                  ("steps", "steps"), ("step", "steps"), ("disclaimer", "disclaimer"))


def _infer_kind(section):
    """لو الموديل نسي kind، بنستنبطه من id القسم."""
    sid = str(section.get("id") or "").lower()
    for prefix, kind in KIND_BY_PREFIX:
        if sid.startswith(prefix):
            return kind
    return None


def validate(script):
    if not isinstance(script, dict):
        raise ScriptError("رد الموديل مش كائن JSON.")
    if not script.get("sections"):
        raise ScriptError("السكريبت مفيهوش sections.")
    total = len(script["sections"])
    for i, section in enumerate(script["sections"]):
        if not section.get("kind"):
            section["kind"] = (section.get("type") or _infer_kind(section)
                               or ("hook" if i == 0 else "disclaimer" if i == total - 1 else "point"))
        if not section.get("id"):
            section["id"] = "%s-%d" % (section["kind"], i)
    for section in script["sections"]:
        if not section.get("kind") or section["kind"] not in ("hook", "context", "point", "steps", "disclaimer"):
            raise ScriptError("قسم بنوع مش معروف: %r" % section.get("kind"))
        for beat in section.get("beats") or []:
            if not numbers.normalize(beat.get("sentence") or "").strip():
                raise ScriptError("بيت من غير نص منطوق في %s." % section.get("id"))
            card = beat.get("card")
            if not isinstance(card, dict) or not (card.get("title") or card.get("lines")):
                raise ScriptError("بيت من غير كارت في %s." % section.get("id"))
    return script


def generate(topic, sheet, cfg, generate_json=None, model=None, kind="long"):
    """بيكلّم Gemini ويرجع السكريبت متحقق الشكل."""
    if generate_json is None:
        import llm  # استيراد متأخر: محتاج GEMINI_API_KEY
        generate_json = llm.generate_json
    words = cfg["script"] if kind == "long" else cfg["short_script"]
    prompt = build_prompt(topic, sheet, cfg, kind=kind)
    script = generate_json(prompt, model or "gemini-3.5-flash", words["temperature"])
    return validate(script)


def normalize_short(script, sheet, cfg):
    """يضمن إن الـShort المستقل مربوط بالوقائع وفيه جملة المسؤولية وسطر التاريخ.

    الموديل ساعات بينسى fact_ids أو جملة المسؤولية؛ الكود بيضيفهم بنصهم الرسمي بدل
    ما السكريبت كله يفشل عند البوابة.
    """
    from . import numbers as nums
    as_of = sheet.as_of()
    voice_line = cfg["as_of"]["voice_template"].format(
        as_of=as_of, as_of_words=nums.date_words(as_of))
    screen_line = cfg["as_of"]["screen_template"].format(
        as_of=as_of, as_of_words=nums.date_words(as_of))
    disclaimer = cfg["end_card"]["disclaimer"]

    sections = script.get("sections") or []
    for section in sections:
        if section.get("kind") != "disclaimer" and not section.get("fact_ids"):
            section["fact_ids"] = list(sheet.ids)

    disc = [s for s in sections if s.get("kind") == "disclaimer"]
    if not disc:
        sections.append({"id": "disclaimer", "kind": "disclaimer", "heading": "قبل ما تقرر",
                         "fact_ids": list(sheet.ids),
                         "beats": [{"sentence": "%s %s" % (disclaimer, voice_line),
                                    "card": {"tone": "fact", "icon": "warn",
                                             "title": "تنبيه", "lines": [screen_line]}}]})
    else:
        section = disc[0]
        beats = section.setdefault("beats", [])
        if not beats:
            beats.append({"sentence": "", "card": {"tone": "fact", "icon": "warn", "title": "تنبيه",
                                                   "lines": [screen_line]}})
        first = beats[0]
        text = str(first.get("sentence") or "")
        if nums.normalize(disclaimer) not in nums.normalize(text):
            first["sentence"] = (text + " " + disclaimer).strip()
        text = str(first.get("sentence") or "")
        if nums.normalize(voice_line) not in nums.normalize(text):
            first["sentence"] = (text + " " + voice_line).strip()
        card = first.setdefault("card", {"tone": "fact", "icon": "warn", "title": "تنبيه", "lines": []})
        lines = card.setdefault("lines", [])
        if nums.normalize(screen_line) not in nums.normalize(" ".join(lines)):
            lines.append(screen_line)
    script["sections"] = sections
    return script
