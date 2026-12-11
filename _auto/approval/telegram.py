"""تليجرام من غير سيرفر ولا webhook: getUpdates و sendMessage بس.

الأمان:
- التوكن والـ chat_id من البيئة (GitHub Secrets) ومش بيتطبعوا في أي لوج.
- البوت بيقبل من chat_id واحد بس، وأي حساب تاني بيتجاهله تمامًا.
"""
import json
import os
import time

API = "https://api.telegram.org/bot%s/%s"


class TelegramError(Exception):
    pass


def _mask(value):
    if not value:
        return ""
    return "%s…%s" % (value[:4], value[-2:]) if len(value) > 8 else "***"


class Telegram:
    def __init__(self, token=None, chat_id=None, http=None, log=print):
        self.token = (token or os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
        self.chat_id = str(chat_id or os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
        self.log = log
        if http is None:
            from discovery import net as net_mod
            http = net_mod
        self.http = http

    @property
    def configured(self):
        return bool(self.token and self.chat_id)

    def _call(self, method, payload, timeout=25):
        if not self.token:
            raise TelegramError("TELEGRAM_BOT_TOKEN مش متظبط")
        url = API % (self.token, method)
        try:
            data = self.http.post_json(url, payload, timeout=timeout, retries=0)
        except Exception as e:
            raise TelegramError("تليجرام مش رادّ (%s)" % self._redact(str(e)))
        if not isinstance(data, dict) or not data.get("ok"):
            desc = (data or {}).get("description") if isinstance(data, dict) else ""
            raise TelegramError("تليجرام رفض الطلب: %s" % self._redact(desc or "سبب غير معروف"))
        return data.get("result")

    def _redact(self, text):
        out = str(text or "")
        if self.token:
            out = out.replace(self.token, "***")
        return out

    def send(self, text, keyboard=None):
        payload = {"chat_id": self.chat_id, "text": text[:4000],
                   "disable_web_page_preview": True}
        if keyboard:
            payload["reply_markup"] = {"inline_keyboard": keyboard}
        return self._call("sendMessage", payload)

    def answer_callback(self, callback_id, text=""):
        return self._call("answerCallbackQuery",
                          {"callback_query_id": callback_id, "text": text[:190]})

    def get_updates(self, offset=0, limit=50, poll_timeout=0):
        payload = {"offset": int(offset or 0), "limit": limit,
                   "timeout": poll_timeout,
                   "allowed_updates": ["callback_query", "message"]}
        return self._call("getUpdates", payload, timeout=30) or []

    def drain(self, offset=0):
        """يسحب كل الرسائل القديمة ويرجّع آخر offset — عشان منقراش ردود قديمة."""
        updates = self.get_updates(offset)
        for u in updates:
            offset = max(offset, int(u.get("update_id") or 0) + 1)
        return offset

    def from_allowed(self, update):
        """الفحص الأمني: chat_id واحد بس، وغيره بيتجاهل بصمت."""
        chat = ((update.get("callback_query") or {}).get("message") or {}).get("chat") \
            or (update.get("message") or {}).get("chat") or {}
        return str(chat.get("id") or "") == self.chat_id


def wait_for_decision(tg, handler, stop_at, poll_seconds=15, sleep=time.sleep, clock=time.time,
                      log=print):
    """حلقة قراءة الردود لحد الميعاد. handler بياخد update ويرجّع قرار أو None."""
    offset = handler.offset
    decision = None
    while clock() < stop_at:
        try:
            updates = tg.get_updates(offset)
        except TelegramError as e:
            log("[approval] %s" % e)
            sleep(min(poll_seconds, 10))
            continue
        for update in updates:
            offset = max(offset, int(update.get("update_id") or 0) + 1)
            handler.offset = offset
            try:
                decision = handler.handle(update)
            except Exception as e:  # أي رد غريب ما يوقفش الخط
                log("[approval] رد مش مفهوم: %s" % e)
                decision = None
            if decision:
                return decision
        if not updates:
            sleep(poll_seconds)
    return None
