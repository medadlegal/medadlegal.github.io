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


class ScriptError(SystemExit):
    pass


def build_prompt(topic, sheet, cfg):
    as_of = sheet.as_of()
    values = {
        "TOPIC": topic,
        "FACTS": sheet.block(),
        "AS_OF": as_of,
        "VOICE_LINE": cfg["as_of"]["voice_template"].format(as_of=as_of),
        "SCREEN_LINE": cfg["as_of"]["screen_template"].format(as_of=as_of),
        "MIN_POINTS": cfg["long"]["min_points"],
        "MAX_POINTS": cfg["long"]["max_points"],
        "MIN_BEATS": cfg["long"]["beats_per_section_min"],
        "MAX_BEATS": cfg["long"]["beats_per_section_max"],
        "MIN_STEPS": cfg["long"]["min_steps"],
        "MAX_STEPS": cfg["long"]["max_steps"],
        "MIN_WORDS": cfg["script"]["min_words"],
        "MAX_WORDS": cfg["script"]["max_words"],
        "TARGET_WORDS": cfg["script"]["target_words"],
    }
    prompt = PROMPT
    for key, value in values.items():
        prompt = prompt.replace("{{%s}}" % key, str(value))
    return prompt


def validate(script):
    if not isinstance(script, dict):
        raise ScriptError("رد الموديل مش كائن JSON.")
    if not script.get("sections"):
        raise ScriptError("السكريبت مفيهوش sections.")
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


def generate(topic, sheet, cfg, generate_json=None, model=None):
    """بيكلّم Gemini ويرجع السكريبت متحقق الشكل."""
    if generate_json is None:
        import llm  # استيراد متأخر: محتاج GEMINI_API_KEY
        generate_json = llm.generate_json
    prompt = build_prompt(topic, sheet, cfg)
    script = generate_json(prompt, model or "gemini-3.5-flash", cfg["script"]["temperature"])
    return validate(script)
