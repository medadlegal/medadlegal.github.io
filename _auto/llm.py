#!/usr/bin/env python3
"""الاتصال بموديلات Gemini: نص (JSON) وصوت (TTS).

مفتاح واحد بس: GEMINI_API_KEY (بيتحط في GitHub Secrets، ومش في الكود).
لو المفتاح مش موجود، أي دالة هنا بتوقف الخط برسالة واضحة.
"""
import base64
import json
import os
import struct
import time
import urllib.error
import urllib.request

API = "https://generativelanguage.googleapis.com/v1beta"

SAFETY = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_ONLY_HIGH"},
]


def api_key():
    key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key:
        raise SystemExit(
            "GEMINI_API_KEY مش موجود. ضيفه في GitHub Secrets (Settings > Secrets and variables > Actions)."
        )
    return key


def _post(path, body, timeout=180):
    url = "%s/%s?key=%s" % (API, path, api_key())
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _post_with_retry(path, body, tries=3, timeout=180):
    last = None
    for i in range(tries):
        try:
            return _post(path, body, timeout=timeout)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:600]
            last = "HTTP %s: %s" % (e.code, detail)
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(5 * (i + 1))
                continue
            raise SystemExit("Gemini رفض الطلب — %s" % last)
        except urllib.error.URLError as e:
            last = str(e)
            time.sleep(5 * (i + 1))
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
            "maxOutputTokens": 16384,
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
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    _pcm_to_wav(base64.b64decode(inline["data"]), out_path)
    return out_path
