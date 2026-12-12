#!/usr/bin/env python3
"""الاتصال بموديلات Gemini: نص (JSON) وصوت (TTS).

مفتاح واحد بس: GEMINI_API_KEY (بيتحط في GitHub Secrets، ومش في الكود).
لو المفتاح مش موجود، أي دالة هنا بتوقف الخط برسالة واضحة.
"""
import base64
import json
import math
import os
import struct
import time
import urllib.error
import urllib.request

import quota

API = "https://generativelanguage.googleapis.com/v1beta"

SAFETY = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_ONLY_HIGH"},
]


_KEYS = None
_KEY_IDX = 0


def api_keys():
    """قائمة المفاتيح بالترتيب: GEMINI_API_KEY ثم GEMINI_API_KEY_2 ثم GEMINI_API_KEY_3."""
    global _KEYS
    if _KEYS is None:
        found = []
        for name in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
            v = (os.environ.get(name) or "").strip()
            if v:
                found.append((name, v))
        if not found:
            raise SystemExit(
                "GEMINI_API_KEY مش موجود. ضيفه في GitHub Secrets (Settings > Secrets and variables > Actions)."
            )
        _KEYS = found
    return _KEYS


def api_key():
    return api_keys()[_KEY_IDX][1]


def _next_key():
    """ينقل للمفتاح اللي بعده. بيرجع True لو فيه مفتاح تاني، False لو كلهم خلصوا."""
    global _KEY_IDX
    if _KEY_IDX + 1 < len(api_keys()):
        _KEY_IDX += 1
        return True
    return False


def _post(path, body, timeout=180):
    quota.add(1)
    url = "%s/%s?key=%s" % (API, path, api_key())
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _post_with_retry(path, body, tries=3, timeout=180):
    last = None
    i = 0
    switched = 0
    while i < tries:
        i += 1
        try:
            return _post(path, body, timeout=timeout)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:400]
            last = "HTTP %s: %s" % (e.code, detail)
            if e.code == 429:
                if _next_key():
                    switched += 1
                    print("[keys] حصة المفتاح %d خلصت — بنحوّل للمفتاح %d من %d"
                          % (_KEY_IDX, _KEY_IDX + 1, len(api_keys())), flush=True)
                    i -= 1  # التحويل مش محاولة فاشلة
                    continue
                raise SystemExit(
                    "حصص كل مفاتيح Gemini خلصت (%d مفتاح) — %s" % (len(api_keys()), last)
                )
            if e.code in (500, 502, 503, 504):
                time.sleep(5 * i)
                continue
            raise SystemExit("Gemini رفض الطلب — %s" % last)
        except urllib.error.URLError as e:
            last = str(e)
            time.sleep(5 * i)
    raise SystemExit("Gemini مش رادّ بعد %d محاولات — %s" % (tries, last))


def _text_of(resp):
    cands = resp.get("candidates") or []
    if not cands:
        block = (resp.get("promptFeedback") or {}).get("blockReason")
        raise SystemExit("مفيش رد من الموديل%s" % (" (السبب: %s)" % block if block else ""))
    parts = ((cands[0].get("content") or {}).get("parts")) or []
    return "".join(p.get("text", "") for p in parts).strip()


def generate_json(prompt, model, temperature=0.7, tries=2):
    """بيرجع dict. لو الرد مش JSON نضيف، بيحاول تاني مرة واحدة."""
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
            "maxOutputTokens": 32768,
        },
        "safetySettings": SAFETY,
    }
    raw = ""
    for attempt in range(tries):
        raw = _text_of(_post_with_retry("models/%s:generateContent" % model, body))
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # بعض الردود بتيجي ملفوفة في ```json
            cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                if attempt == tries - 1:
                    raise SystemExit("رد الموديل مش JSON:\n%s" % raw[:800])
    raise SystemExit("رد الموديل مش JSON")


def wav_payload(blob):
    """بيرجّع (pcm, rate, channels, width) من رد TTS.

    المزوّد بيرجّع WAV كامل: fmt + data + C2PA (٧٧٠٨ بايت ميتاداتا). لو لفّينا
    البايتات كلها في WAV تاني، الميتاداتا بتتقرا كصوت — ٠.١٦ ثانية ضوضاء في آخر
    كل مقطع، وده اللي كان بيعمل «القطع» عند المستشار. فبناخد الـdata chunk بس.
    لو الرد PCM خام من غير هيدر، بنرجّعه زي ما هو.
    """
    if blob[:4] != b"RIFF" or blob[8:12] != b"WAVE":
        return blob, 24000, 1, 2
    rate, channels, width = 24000, 1, 2
    i = 12
    while i + 8 <= len(blob):
        cid = blob[i:i + 4]
        size = struct.unpack("<I", blob[i + 4:i + 8])[0]
        body = blob[i + 8:i + 8 + size]
        if cid == b"fmt " and size >= 16:
            _, channels, rate = struct.unpack("<HHI", body[:8])
            width = max(1, struct.unpack("<H", body[14:16])[0] // 8)
        elif cid == b"data":
            return body, rate, channels, width
        i += 8 + size + (size & 1)
    return blob, rate, channels, width


def _pcm_to_wav(pcm, path, rate=24000, channels=1, width=2):
    with open(path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", 36 + len(pcm)))
        f.write(b"WAVEfmt ")
        f.write(struct.pack("<IHHIIHH", 16, 1, channels, rate, rate * channels * width,
                            channels * width, width * 8))
        f.write(b"data")
        f.write(struct.pack("<I", len(pcm)))
        f.write(pcm)


def speak(text, out_path, model, voice):
    """بيحوّل سطر واحد لـ WAV. بيرجع مسار الملف."""
    body = {
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}
            },
        },
        "safetySettings": SAFETY,
    }
    resp = _post_with_retry("models/%s:generateContent" % model, body)
    cands = resp.get("candidates") or []
    if not cands:
        raise SystemExit("TTS مردّش صوت للسطر: %s" % text[:60])
    parts = ((cands[0].get("content") or {}).get("parts")) or []
    inline = None
    for p in parts:
        if p.get("inlineData") or p.get("inline_data"):
            inline = p.get("inlineData") or p.get("inline_data")
            break
    if not inline or not inline.get("data"):
        raise SystemExit("TTS رجع رد من غير صوت: %s" % text[:60])
    pcm, rate, channels, width = wav_payload(base64.b64decode(inline["data"]))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    _pcm_to_wav(pcm, out_path, rate=rate, channels=channels, width=width)
    return out_path

def process_wav(path, proc, dst=None):
    """سلسلة معالجة الصوت المعتمدة (atempo + lowpass + fades + peak + resample).

    نفس ترتيب gen_v4.py اللي أنتج الملف اللي المستشار اعتمده. بتشتغل على الملف نفسه
    أو على dst. القيم كلها من cfg["voice"]["processing"] — مفيش قيم مكتوبة هنا.
    """
    import subprocess
    if not proc:
        return path
    dst = dst or path
    tmp = dst + ".tmp.wav"
    # الذروة المقاسة → جين لحد peak_target
    import array
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-f", "s16le", "-"],
                       capture_output=True)
    a = array.array("h")
    a.frombytes(r.stdout[:len(r.stdout) // 2 * 2])
    peak = max((abs(v) for v in a), default=0)
    if peak < 200:          # ملف صامت أو تجريبي — مفيش معنى لتطبيع ذروته
        return path
    target = float(proc.get("peak_target", 0.75))
    gain_db = 20.0 * math.log10(target * 32767.0 / peak)
    gain_db = max(-12.0, min(24.0, gain_db))   # حارس: ممنوع جين يحرق الملف
    fi = float(proc.get("fade_in_seconds", 0.02))
    fo = float(proc.get("fade_out_seconds", 0.02))
    chain = ("lowpass=f=%d:poles=%d,afade=t=in:st=0:d=%.3f,areverse,afade=t=in:st=0:d=%.3f,areverse,"
             "volume=%.2fdB,atempo=%.4f,aresample=%d" % (
                 int(proc.get("lowpass_hz", 10000)), int(proc.get("lowpass_poles", 2)), fi, fo,
                 gain_db, float(proc.get("atempo", 1.0)), int(proc.get("resample_hz", 48000))))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-af", chain,
                    "-ac", "1", "-ar", str(int(proc.get("resample_hz", 48000))),
                    "-c:a", "pcm_s16le", tmp], check=True)
    os.replace(tmp, dst)
    return dst
