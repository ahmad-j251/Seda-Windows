"""System control: open apps/sites, volume, lock, screenshots, power."""
import ctypes
import datetime
import os
import re
import subprocess
import webbrowser
from pathlib import Path

# Normalized (lowercase, ZWNJ -> space) keys are matched as substrings.
APPS = {
    "مرورگر": "start msedge",
    "مرورگر وب": "start msedge",
    "کروم": "start chrome",
    "گوگل کروم": "start chrome",
    "فایرفاکس": "start firefox",
    "یوتیوب": "start https://www.youtube.com",
    "گیت هاب": "start https://github.com",
    "جیمیل": "start https://mail.google.com",
    "اینستاگرام": "start https://www.instagram.com",
    "توییتر": "start https://twitter.com",
    "لینکدین": "start https://www.linkedin.com",
    "دیجی کالا": "start https://www.digikala.com",
    "کوئرا": "start https://quera.org",
    "نوت پد": "start notepad",
    "دفترچه یادداشت": "start notepad",
    "ماشین حساب": "start calc",
    "نقاشی": "start mspaint",
    "تسک منیجر": "start taskmgr",
    "مدیریت وظایف": "start taskmgr",
    "فایل اکسپلورر": "start explorer",
    "اکسپلورر": "start explorer",
    "این کامپیوتر": "start explorer",
    "تنظیمات": "start ms-settings:",
    "ترمینال": "start cmd",
    "کامند": "start cmd",
    "ورد": "start winword",
    "اکسل": "start excel",
    "پاورپوینت": "start powerpnt",
    "اسپاتیفای": "start spotify",
    "تلگرام": "start telegram",
    "واتساپ": "start whatsapp",
    "دیسکورد": "start discord",
}

VK_VOLUME_UP, VK_VOLUME_DOWN, VK_VOLUME_MUTE = 0xAF, 0xAE, 0xAD
_KEYUP = 0x0002


def _press(vk: int):
    u = ctypes.windll.user32
    u.keybd_event(vk, 0, 0, 0)
    u.keybd_event(vk, 0, _KEYUP, 0)


def _clean(target: str) -> str:
    t = (target or "").strip(" .؟?،")
    t = re.sub(r"^(?:لطفا|برام|برای من|دیگه)\s*", "", t)
    return re.sub(r"\s*(?:رو|را|لطفا|برام)\s*$", "", t).strip()


def _open(target: str) -> str:
    t = _clean(target)
    if not t:
        return "چی رو باز کنم؟"
    if re.search(r"(?:https?://|www\.|\.(?:com|ir|org|net|io))", t):
        url = t if t.startswith("http") else "https://" + t
        webbrowser.open(url)
        return f"{url} رو باز کردم"
    for key, cmd in APPS.items():
        if key in t:
            subprocess.Popen(cmd, shell=True)
            return f"«{key}» رو باز کردم"
    try:
        os.startfile(t)
        return "باز کردم"
    except Exception:
        return f"نتونستم «{t}» رو باز کنم"


def _h_open(m, brain):
    t = _clean((m.group(1) or "").strip() or (m.group(2) or "").strip())
    if not t:
        return "چی رو باز کنم؟"
    return _open(t)


def _h_confirm(cmd: str, confirm_label: str, prompt: str):
    def handler(m, brain):
        def do():
            subprocess.run(cmd, shell=True)
            return confirm_label
        return brain.ask_confirm(prompt, do)
    return handler


def _h_lock(m, brain):
    ctypes.windll.user32.LockWorkStation()
    return "قفل شد"


def _h_screenshot(m, brain):
    from PIL import ImageGrab
    d = Path.home() / "Pictures" / "Seda Screenshots"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{datetime.datetime.now():%Y-%m-%d_%H-%M-%S}.png"
    ImageGrab.grab().save(p)
    return f"اسکرین شات ذخیره شد: {p.name}"


def _h_cancel_shutdown(m, brain):
    subprocess.run("shutdown /a", shell=True)
    return "خاموش شدن لغو شد"


RULES = [
    # open apps / sites (verb-first, then noun-first)
    (r"(?:باز کن|اجرا کن|باز شو)\s*(.*)", _h_open),
    (r"(.+?)\s*(?:رو |را )?(?:باز کن|اجرا کن)\s*$", _h_open),
    # volume
    (r"(?:ولوم|صدا|volume).{0,10}(?:بالا|زیاد|بلندتر)",
     lambda m, b: (_press(VK_VOLUME_UP), "صدا بالاتر شد")[1]),
    (r"(?:ولوم|صدا|volume).{0,10}(?:پایین|کم|کمتر)",
     lambda m, b: (_press(VK_VOLUME_DOWN), "صدا پایین اومد")[1]),
    (r"(?:میوت|بی صدا|صدا رو قطع|قطع صدا|mute)",
     lambda m, b: (_press(VK_VOLUME_MUTE), "صدا قطع/وصل شد")[1]),
    # power (cancel first so "لغو خاموش" isn't caught by the shutdown rule)
    (r"(?:لغو (?:کن )?(?:خاموش|شات داون|shutdown))", _h_cancel_shutdown),
    (r"(?:کامپیوتر|سیستم|لپ تاپ)?.{0,6}(?:خاموش کن|شات داون|shutdown)",
     _h_confirm("shutdown /s /t 120",
                "دو دقیقه دیگه خاموش میشه؛ برای لغو بگو: لغو خاموش",
                "کامپیوتر رو خاموش کنم؟ بگو بله یا نه")),
    (r"(?:ری ?استارت|ریسارت|restart)",
     _h_confirm("shutdown /r /t 120",
                "دو دقیقه دیگه ری استارت میشه؛ برای لغو بگو: لغو خاموش",
                "سیستم رو ری استارت کنم؟ بگو بله یا نه")),
    (r"(?:صفحه رو )?قفل (?:کن|شو)|قفل صفحه", _h_lock),
    (r"(?:اسکرین شات|عکس از صفحه|عکس از نمایشگر|screenshot)", _h_screenshot),
]
