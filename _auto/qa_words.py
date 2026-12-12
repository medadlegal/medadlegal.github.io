#!/usr/bin/env python3
"""توقيت الكلام الحقيقي من الصوت + كابشن SRT على مستوى الكلمة + مقارنة بالسكربت.

الاستخدام:
  ~/venvs/whisperx/bin/python qa_words.py voice.wav script.txt out_dir [--model small]

بيطلع: out_dir/words.json (توقيت كل كلمة)، out_dir/words.srt، وتقرير فروق بين
اللي اتقال واللي مكتوب في السكربت (كلمات اتلخبطت أو اتقالت غلط).
"""
import sys, os, json, re, difflib

def norm(s):
    s = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", s or "")   # تشكيل وتطويل
    s = re.sub(r"[^\w\u0600-\u06FF\s]", " ", s)
    return [w for w in s.split() if w]

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return "%02d:%02d:%06.3f" % (h, m, s)

def main():
    voice, script_path, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    model_name = "small"
    if "--model" in sys.argv:
        model_name = sys.argv[sys.argv.index("--model") + 1]
    os.makedirs(out_dir, exist_ok=True)
    script = open(script_path, encoding="utf-8").read().strip()
    from faster_whisper import WhisperModel
    m = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=1)
    segs, info = m.transcribe(voice, language="ar", word_timestamps=True,
                              beam_size=1, vad_filter=True, initial_prompt=script)
    words = [{"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3),
              "p": round(getattr(w, "probability", 0) or 0, 3)}
             for s in segs for w in (s.words or []) if w.word.strip()]
    json.dump({"voice": voice, "model": model_name, "words": words},
              open(os.path.join(out_dir, "words.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    # SRT على مستوى الكلمة (سطر لكل كلمة) — للمونتاج اللي بيحرك الكلمة وقت نطقها
    with open(os.path.join(out_dir, "words.srt"), "w", encoding="utf-8") as f:
        for i, w in enumerate(words, 1):
            f.write("%d\n%s --> %s\n%s\n\n" % (i, ts(w["start"]).replace(".", ","),
                                               ts(max(w["end"], w["start"] + 0.08)).replace(".", ","),
                                               w["w"]))
    # تقرير الفروق: اللي اتقال فعلاً مقابل السكربت
    said, want = norm(" ".join(w["w"] for w in words)), norm(script)
    diffs = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=want, b=said).get_opcodes():
        if op != "equal":
            diffs.append({"script": " ".join(want[i1:i2]), "heard": " ".join(said[j1:j2])})
    low = [w for w in words if w["p"] and w["p"] < 0.5]
    print(json.dumps({"words": len(words), "script_words": len(want),
                      "diffs": diffs, "low_confidence": [w["w"] for w in low][:20]},
                     ensure_ascii=False, indent=1))
    print("files:", os.path.join(out_dir, "words.json"), os.path.join(out_dir, "words.srt"))
    return 0 if not diffs else 2

if __name__ == "__main__":
    sys.exit(main())
