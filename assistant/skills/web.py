"""Web helpers: Google search, Wikipedia summaries (no API key needed)."""
import re
import urllib.parse
import webbrowser

import requests

UA = {"User-Agent": "SedaAssistant/1.0 (voice assistant)", "Accept-Language": "fa,en"}


def wiki_summary(term: str):
    """Persian Wikipedia summary for a term, or None."""
    if not term:
        return None
    try:
        s = requests.get(
            "https://fa.wikipedia.org/w/api.php",
            params={"action": "opensearch", "search": term,
                    "limit": 1, "format": "json"},
            headers=UA, timeout=8).json()
        titles = (s or [None, []])[1]
        if not titles:
            return None
        title = titles[0]
        r = requests.get(
            f"https://fa.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}",
            headers=UA, timeout=8).json()
        return r.get("extract")
    except Exception:
        return None


def _clean_query(q: str) -> str:
    q = re.sub(r"\s*(?:رو|را|درباره|تو گوگل|در گوگل|گوگل|برام|بگو)\s*$", "", (q or "").strip())
    q = re.sub(r"^(?:برام|بگو)\s+", "", q)
    return q.strip(" .؟?،")


def _h_search(m, brain):
    q = _clean_query(m.group(1) or "")
    if not q:
        return "چی رو سرچ کنم؟"
    webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(q))
    return f"نتایج «{q}» رو تو مرورگر باز کردم"


RULES = [
    (r"(?:سرچ کن|سرچ|جست ?و ?جو کن|جست ?جو)(?: کن)?\s*(.*)", _h_search),
    (r"گوگل کن\s*(.*)", _h_search),
    (r"^گوگل\s+(.+)$", _h_search),
]
