"""Media keys, YouTube music playback, clipboard reading, typing text."""
import ctypes
import re
import subprocess
import webbrowser

VK_PLAY_PAUSE, VK_NEXT, VK_PREV = 0xB3, 0xB0, 0xB1

_CONTROL_WORDS = {
    "نگه دار", "پاز", "استپ", "توقف", "قطع کن", "ادامه بده", "پخش کن", "بزن",
    "پلی", "بعدی", "قبلی", "اهنگ", "ترک", "موزیک", "موسیقی", "رو", "کن", "دوباره",
}

_INPUT_KEYBOARD = 1
_KEYEVENTF_UNICODE = 0x0004
_KEYEVENTF_KEYUP = 0x0002


def _press(vk: int):
    u = ctypes.windll.user32
    u.keybd_event(vk, 0, 0, 0)
    u.keybd_event(vk, 0, _KEYEVENTF_KEYUP, 0)


def type_text(s: str) -> bool:
    """Send unicode text to the focused window via SendInput."""
    if not s:
        return False

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", ctypes.LONG), ("dy", ctypes.LONG),
                    ("mouseData", ctypes.DWORD), ("dwFlags", ctypes.DWORD),
                    ("time", ctypes.DWORD), ("dwExtraInfo", ctypes.c_void_p)]

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", ctypes.WORD), ("wScan", ctypes.WORD),
                    ("dwFlags", ctypes.DWORD), ("time", ctypes.DWORD),
                    ("dwExtraInfo", ctypes.c_void_p)]

    class INPUT(ctypes.Structure):
        class _U(ctypes.Union):
            _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]
        _anonymous_ = ("u",)
        _fields_ = [("type", ctypes.DWORD), ("u", _U)]

    u = ctypes.windll.user32
    for ch in s:
        code = ord(ch)
        flags = _KEYEVENTF_UNICODE
        if ch in "\n\r":
            code, flags = 0x0D, 0  # Enter as a real key press
        down = INPUT(_INPUT_KEYBOARD, KEYBDINPUT(0, code, flags, 0, None))
        up = INPUT(_INPUT_KEYBOARD, KEYBDINPUT(0, code, flags | _KEYEVENTF_KEYUP, 0, None))
        if not u.SendInput(1, ctypes.byref(down), ctypes.sizeof(INPUT)):
            return False
        u.SendInput(1, ctypes.byref(up), ctypes.sizeof(INPUT))
    return True


def _read_clipboard() -> str:
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
            capture_output=True, text=True, timeout=8)
        return (r.stdout or "").strip()
    except Exception:
        return ""


def _h_music(m, brain):
    q = m.group(1) or ""
    q = re.sub(r"\s*(?:اهنگ|ترک|موزیک|موسیقی)\s+(.*)$", r"\1", q)
    q = re.sub(r"^(?:یه|یک)\s+", "", q)
    q = re.sub(r"\s*(?:رو|را)\s*$", "", q).strip()
    if not q or q in _CONTROL_WORDS:
        return None  # let plain "بزن/پخش کن" toggle play/pause instead
    if brain.app.cfg.get("online", {}).get("enabled", True) is False:
        return "برای پخش از یوتیوب اینترنت لازمه"
    import requests
    try:
        r = requests.get("https://www.youtube.com/results",
                         params={"search_query": q},
                         headers={"User-Agent": "Mozilla/5.0",
                                  "Accept-Language": "en"},
                         timeout=10)
        ids = re.findall(r'"videoId":"([\w-]{11})"', r.text)
        if not ids:
            return f"چیزی برای «{q}» پیدا نکردم"
        webbrowser.open("https://www.youtube.com/watch?v=" + ids[0])
        return f"«{q}» رو از یوتیوب پخش میکنم"
    except Exception:
        return "یوتیوب در دسترس نیست"


def _h_clipboard(m, brain):
    text = _read_clipboard()
    if not text:
        return "کلیپ بورد خالیه"
    short = text[:300].replace("\r", " ").replace("\n", " ")
    if len(text) > 300:
        short += "؛ ادامه رو تو لاگ برنامه ببین"
    return short


def _h_type(m, brain):
    s = (m.group(1) or "").strip()
    if not s:
        return "چی رو تایپ کنم؟ مثلا بگو: تایپ کن سلام"
    ok = type_text(s)
    return "تایپ شد" if ok else "تایپ ممکن نشد (روی ویندوز درست اجرا نمیشه؟)"


RULES = [
    (r"(?:اهنگ|ترک|موزیک|موزیک رو).{0,4}(?:بعدی|بعد)|بعدی رو بزن",
     lambda m, b: (_press(VK_NEXT), "ترک بعدی")[1]),
    (r"(?:اهنگ|ترک|موزیک).{0,4}قبلی|قبلی رو بزن",
     lambda m, b: (_press(VK_PREV), "ترک قبلی")[1]),
    (r"^(?:نگه دار|پاز کن|استپ کن|قطع کن|stop|pause)$",
     lambda m, b: (_press(VK_PLAY_PAUSE), "نگه داشتم")[1]),
    (r"^(?:ادامه بده|پخش رو ادامه بده|پخش کن|بزن|پلی|play|resume)$",
     lambda m, b: (_press(VK_PLAY_PAUSE), "پخش")[1]),
    (r"^(?:کلیپ ?بورد|چی کپی کردم|کلیپ بورد رو بخون)$", _h_clipboard),
    (r"^(?:بزن|پخش کن)\s+(.+?)(?:\s+(?:از|رو|در)\s+یوتیوب)?\s*$", _h_music),
    (r"^(?:تایپ کن|بنویس|dictate)\s*(.*)$", _h_type),
]
