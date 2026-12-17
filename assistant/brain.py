"""Intent routing: local skill rules first, then online fallbacks."""
import re
import urllib.parse

from .utils import normalize
from .skills import load_rules

_SMALL_TALK = [
    (r"^(?:سلام|درود|هی|هالو|hello|hi|hey)\b",
     lambda m, b: f"سلام! {b.app.cfg['assistant_name']} اینجاست. بفرمایید؟"),
    (r"^(?:چطوری|خوبی|حالت چطوره|چطوری؟)",
     lambda m, b: "خوبم، مرسی! شما چطورید؟"),
    (r"^(?:مرسی|ممنون|تشکر|thanks|thank you)",
     lambda m, b: "خواهش میکنم!"),
    (r"^(?:وقت بخیر)",
     lambda m, b: "وقت بخیر! بفرمایید؟"),
    (r"^(?:چیکار می تونی بکنی|چیکار میتونی|چه کارهایی|کمک|راهنما|چیکارهایی)",
     lambda m, b: (
         "من سِدا هستم: ساعت و تاریخ، آب و هوا، جستجو، باز کردن برنامه ها، "
         "کنترل صدا، پخش موزیک از یوتیوب، اسکرین شات، تایپ متن، خواندن کلیپ بورد، "
         "و در حالت آنلاین جواب سوال ها رو از هوش مصنوعی میگیرم.")),
    (r"^(?:خداحافظ|خدافظ|بای|bye)",
     lambda m, b: "خداحافظ! تا بعد"),
]


class Brain:
    def __init__(self, app):
        self.app = app
        self.raw = ""
        self.rules = load_rules()
        self.pending = None  # (prompt_text, callable) awaiting بله/نه

    # ------------------------------------------------------------------ core
    def handle(self, text: str) -> str:
        self.raw = text
        n = normalize(text)

        if self.pending:
            prompt, action = self.pending
            self.pending = None
            if re.search(r"\b(?:بله|اره|باشه|اوکی|تایید|yes|ok)\b", n):
                try:
                    return action() or "انجام شد"
                except Exception as e:
                    return f"انجام نشد: {e}"
            if re.search(r"\b(?:نه|لغو|بی ?خیال|no|cancel)\b", n):
                return "باشه، لغو شد"
            # anything else replaces the pending confirmation

        for pat, fn in _SMALL_TALK:
            if re.search(pat, n):
                return fn(None, self) or ""

        for pat, fn in self.rules:
            m = re.search(pat, n)
            if m:
                try:
                    resp = fn(m, self)
                except Exception as e:
                    resp = f"یه خطا پیش اومد: {e}"
                if resp is not None:
                    return resp

        return self._fallback(n)

    def ask_confirm(self, prompt: str, action) -> str:
        self.pending = (prompt, action)
        return prompt

    # -------------------------------------------------------------- fallback
    def _subject(self, n: str) -> str:
        s = re.sub(r"^(?:سدا|سی ?دا|دستیار|assistant|hey|به من|بگو)\s*", "", n)
        s = re.sub(r"\s*(?:چیه|کیه|کیست|درباره|رو بگو|بگو|؟|\?)\s*$", "", s)
        return s.strip()

    def _fallback(self, n: str) -> str:
        online = self.app.cfg.get("online", {})
        key = online.get("llm_api_key")
        if online.get("enabled", True) and key:
            ans = self._ask_llm(n, online, key)
            if ans:
                return ans
        from .skills.web import wiki_summary
        summary = wiki_summary(self._subject(n)) if self._subject(n) else None
        if summary:
            return summary
        import webbrowser
        webbrowser.open("https://www.google.com/search?q=" +
                        urllib.parse.quote(self.raw))
        return "چیزی مطمئن پیدا نکردم؛ نتایج رو تو مرورگر برات باز کردم"

    def _ask_llm(self, n: str, online: dict, key: str) -> str:
        import requests
        try:
            r = requests.post(
                online.get("llm_base_url", "https://api.openai.com/v1").rstrip("/") + "/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": online.get("llm_model", "gpt-4o-mini"),
                    "messages": [
                        {"role": "system", "content":
                            "You are Seda, a concise voice assistant. Reply in Persian "
                            "unless the user writes in English. Answer in at most three "
                            "short sentences; no markdown."},
                        {"role": "user", "content": self.raw},
                    ],
                    "temperature": 0.4,
                    "max_tokens": 300,
                },
                timeout=25)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"[llm] {e}")
            return ""
