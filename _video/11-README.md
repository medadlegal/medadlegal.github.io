# _video — قالب فيديو مِداد / مِداد video template

مجلد داخلي. جيت هاب بيدجز بيبني المستودع بـ Jekyll، وJekyll بيتجاهل أي مجلد بيبدأ بـ `_`،
فالملفات دي مش بتتنشر على الموقع. لو اتحول الموقع لبناء بدون Jekyll (ملف `.nojekyll`) لازم يتشال أو يتأمّن.

Internal folder. GitHub Pages builds this repo with Jekyll, and Jekyll skips any directory
starting with `_`, so nothing here is published to the site. If a `.nojekyll` file is ever
added, revisit this.

---

## التشغيل / Run it

```bash
cd _video
npm install                       # مرة واحدة / once (puppeteer-core)
node render.mjs content/custody-bill-vertical.json   out/custody-bill-vertical-1080x1920.mp4
node render.mjs content/custody-bill-horizontal.json out/custody-bill-horizontal-1920x1080.mp4
```

المطلوب / requirements: Node 18+، `ffmpeg` و`ffprobe` على PATH، وChrome/Chromium
(المسار الافتراضي `/usr/bin/google-chrome`، أو عيّنه في `CHROME_PATH`).
الرندر بيفتح الصفحة `src/scene.html` في متصفح فعلي ويصوّر كل فريم، فالعربي بيتشكّل من المتصفح
نفسه (مفيش رسم حروف يدوي) والأرقام والروابط اللاتينية معزولة اتجاهيًا.

أعلام مفيدة / useful flags:

- `--frames A-B --frame-dir DIR` يرندر مدى فريمات بس (شغل مجزّأ؛ الرندر الكامل بطيء)
- `--frames N-N --frame-dir DIR` فريم واحد PNG للمراجعة بالعين
- `--audio-only` يبني الميكس الصوتي ويقيسه من غير فريمات
- `--crf 18` جودة (افتراضي 18؛ 22 لأحجام أصغر)

تقسيم الشغل اللي بنستخدمه / how we actually render:

```bash
node render.mjs content/custody-bill-vertical.json out/x.mp4 --frames 0-1100    --frame-dir /tmp/fv
node render.mjs content/custody-bill-vertical.json out/x.mp4 --frames 1100-2136 --frame-dir /tmp/fv
node render.mjs content/custody-bill-vertical.json out/custody-bill.wav --audio-only
ffmpeg -framerate 30 -start_number 0 -i /tmp/fv/f%05d.png -i out/custody-bill.wav \
  -frames:v 2136 -c:v libx264 -preset fast -crf 22 -maxrate 1800k -bufsize 3600k \
  -pix_fmt yuv420p -profile:v high -c:a aac -b:a 160k -ar 48000 -shortest \
  -movflags +faststart out/custody-bill-vertical-1080x1920.mp4
```

---

## شكل ملف المحتوى / Content file shape

مثال حقيقي مختصر من `content/custody-bill-vertical.json`:

```jsonc
{
  "theme": "spec",                       // SPEC palette (default). "legacy" = look القديم
  "meta":  { "width": 1080, "height": 1920, "fps": 30 },
  "brand": { "logo": "../assets/medad-logo.svg",
             "wordmark": { "ar": "مِداد", "en": "MEDAD" } },
  "audio": {
    "music": "assets/music-bed-long.m4a",
    "narration": [ { "at": 0, "file": "voice-cb/v01.wav", "tail": 0.3 },
                   { "at": "end", "file": "voice-cb/v15.wav", "tail": 0.5 } ],
    "tail": 0.6, "underVoiceDb": 8, "duckDb": 20,
    "targetLufs": -14, "truePeak": -1, "levelLines": true
  },
  "beats": [
    { "type": "hook", "duration": 3.98, "audience": "مشروع قانون الأسرة",
      "sentence": "ده [[مشروع قانون]]. الأب التاني في الحضانة؟",
      "card": { "tone": "fact", "hero": true,
                "title": "[[مشروع]] قانون الأسرة.. الأب بقى في الترتيب التاني للحضانة؟" } },

    { "type": "card", "duration": 4.44, "keepUntil": 3,
      "sentence": "[[المادة مية وخمستاشر]] من مشروع قانون الأسرة",
      "card": { "tone": "fact", "icon": "document", "title": "مشروع قانون الأسرة، المادة ١١٥",
                "lines": ["«وتثبت الحضانة [[[للأم]]] [[[ثم للأب]]] [[[ثم للمحارم من النساء]]] …»"],
                "hlTimes": [4.64, 5.54, 6.74] } },

    { "type": "card", "duration": 5.42, "sentence": "…",
      "card": { "tone": "fact step", "badge": "١", "x": 1000, "y": 0, "keepUntil": 12,
                "title": "لو عندك نزاع حضانة دلوقتي، القانون الساري هو اللي بيتطبق" } }
  ],

  "end": { "duration": 3.97, "staticHold": 1.0,
           "tagline": "حقك بسنده", "button": "استشر الآن",
           "name": "الأستاذ محمود هشام، المحامي",
           "lines": ["واتساب: 01035718878", "medadlegal.github.io"],
           "disclaimer": "المحتوى للتوعية القانونية ولا يغني عن استشارة محامٍ" }
}
```

- `beats[]` = المشاهد بالترتيب، و`end` = الكارت الأخير. `duration` بالثواني.
- `sentence` = نص الكابشن المنطوق. `[[كلمة]]` تطلع ذهبي لما تتقال، و`[[[جملة]]]` تظليل.
- `keepUntil: <index>` يخلّي الكارت على الشاشة لحد بداية المشهد رقم index.
- `icon`: scale, document, gavel, child, pen, lock, clock, warn (كلها خط مرسوم).
- `flip: {at, back:{…}}` يقلب الكارت، `strike` + `stamp` للشائعة، `checks` صفوف بعلامة صح.
- `x` / `y` إزاحة الكارت بوحدات التصميم (1920 = ارتفاع الفريم). في 16:9 الخطوات بتتحط
  `x: 1000 / 0 / -1000` عشان تبقى في صف من اليمين للشمال.
- `hlTimes` توقيت كل تظليل من بداية المشهد.

### قواعد بيلتزم بها الرندر / what the renderer guarantees

- منطقة الكابشن محجوزة: مفيش كارت بيدخلها. لو الكارت أطول من المساحة، الخط بيتصغّر
  تلقائيًا لحد ما يبان كامل (مش بيتقص). السجل في `window.__fit` وبيتطبع في `scene ready`.
- الكابشن كلمة كلمة في وقت الكلام، والكلمات المفتاحية بتتحول ذهبي وهي بتتقال.
- النص القانوني بيتكتب بالحرف على الشاشة، والأرقام الشرقية للنص القانوني بس،
  والكلام المنطوق بالمصري.
- نفس المحتوى بيطلع 9:16 أو 16:9 بتغيير `meta.width/height` (التخطيط بيتحجّم من `--s = height/1920`).

---

## الصوت / Audio

```jsonc
"audio": {
  "music": "assets/music-bed-long.m4a",
  "narration": [ { "at": 0, "file": "voice-cb/v01.wav" } ],
  "tail": 0.6,          // ثانية بعد كل سطر
  "underVoiceDb": 8,    // الموسيقى تحت مستوى الكلام المقاس
  "duckDb": 20,         // غطس الموسيقى وقت الكلام (SPEC)
  "targetLufs": -14,    // loudness متكامل للخرج
  "truePeak": -1,       // سقف الـ true peak
  "levelLines": true    // يوحّد مستوى كل سطر كلام قبل المكساج
}
```

- `at` = رقم المشهد؛ السطر بيغطي كل المشاهد لحد السطر اللي بعده، و`"end"` للكارت الأخير.
- الرندر بيقيس طول كل ملف كلام ويطوّل مشهده لوحده لو السطر أطول من المدة المخططة.
- كل سطر بيتطبّع على مستوى واحد، وعليه ليميتر عند -1 dBFS، وبعد المكساج بيتظبط على
  `targetLufs` مع سقف true peak.
- الميكس بيتقاس تاني على الـmp4 النهائي قبل التسليم.

---

## الأصول / Assets

- `assets/medad-logo.svg` — العلامة الحقيقية، مفكوكة من SVG المضمّن في هيدر الموقع.
- `assets/Cairo[slnt,wght].ttf` — خط الجمل (SIL OFL).
- `assets/plex-ar-*.woff2`, `assets/inter-600.woff2` — للعلامة النصية «مِداد / MEDAD».
- `assets/music-bed.m4a` — موسيقى مولّدة داخل المشروع (`tools/make-music.py`)، مفيش حقوق طرف تالت.
- `assets/music-bed-long.m4a` — نفس الموسيقى ممطوطة لـ262 ثانية (نسخة AAC 160k من
  `music-bed-long.wav`). الـwav الأصلي (37.7 MB) مش في المستودع.

## حاجات مش في المستودع / Not in the repo

| الملف | الحجم | إزاي يتولد تاني |
|---|---|---|
| `voice/`, `voice-cb/` (ملفات الكلام) | ~0.5 MB للسطر | تتولّد بـTTS من نص التعليق وتتحط بنفس الأسماء |
| `assets/music-bed-long.wav` | 37.7 MB | `python3 tools/make-music.py` ثم تمديد/تقطيع للمدة المطلوبة، وبعدها `ffmpeg -c:a aac -b:a 160k` |
| `out/*.mp4` | 3–20 MB للفيديو | `node render.mjs` + ffmpeg (الأوامر فوق) |
| `node_modules/` | 34 MB | `npm install` |

كل دول في `.gitignore` ما عدا الـwav الطويل (اتحوّل لـm4a).

---

## المقاسات / Specs

1080×1920 أو 1920×1080، 30fps، H.264 High + AAC 160k/48kHz، `yuv420p`، `+faststart`.
آخر فيديوهين: «مشروع قانون الأسرة — الحضانة» 71.20 ثانية (2135 إطارًا)، -14.1 LUFS،
-1.7 dBTP، 7.2 MB عمودي / 5.8 MB أفقي.

## SPEC theme

`SPEC.md` هو نظام الإنتاج بتاع المستشار وبيحكم كل فيديو جديد. الألوان والخطوط وأحجام النص
في `src/spec.css`. الكروت بتاخد `icon`, `strike`, `stamp`, `flip`, `split`, `checks`,
`hlTimes`, `keepUntil`, `x`, `y`, `badge`, `hero`. أمثلة: `content/custody-bill-*.json`
(فيديو كامل)، `content/thumb-custody-*.json` (تامبنيل)، `content/spec-test-*.json` (شكل مبدئي).
