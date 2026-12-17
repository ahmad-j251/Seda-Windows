import re

# Arabic look-alikes -> Persian, plus Persian/Arabic-Indic digits -> ASCII
_AR2FA = {"ي": "ی", "ك": "ک", "ى": "ی", "ؤ": "و", "إ": "ا", "أ": "ا",
          "آ": "ا", "ة": "ه", "ٱ": "ا", "ئ": "ی"}
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

_UNITS = ["", "یک", "دو", "سه", "چهار", "پنج", "شش", "هفت", "هشت", "نه", "ده",
          "یازده", "دوازده", "سیزده", "چهارده", "پانزده", "شانزده", "هفده", "هجده", "نوزده"]
_TENS = ["", "", "بیست", "سی", "چهل", "پنجاه", "شصت", "هفتاد", "هشتاد", "نود"]


def normalize(text: str) -> str:
    """Lowercase, unify Arabic/Persian letters, drop diacritics & ZWNJ, ASCII digits."""
    t = (text or "").lower()
    for a, b in _AR2FA.items():
        t = t.replace(a, b)
    t = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", t)   # diacritics + tatweel
    t = t.replace("\u200c", " ")                        # ZWNJ -> space
    t = t.translate(_DIGITS)
    return re.sub(r"\s+", " ", t).strip()


def num_to_fa_words(n: int) -> str:
    """Persian words for 0..99 (enough for clock time)."""
    if n < 0 or n > 99:
        return str(n)
    if n < 20:
        return _UNITS[n] or "صفر"
    t, u = divmod(n, 10)
    return _TENS[t] + ((" و " + _UNITS[u]) if u else "")


def net_ok(timeout: float = 2.0) -> bool:
    """Cheap connectivity check."""
    import socket
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=timeout).close()
        return True
    except OSError:
        return False
