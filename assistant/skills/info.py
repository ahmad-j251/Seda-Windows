"""Info skills: clock, Persian calendar date, weather, Wikipedia facts."""
import datetime
import re
import urllib.parse

import requests
import jdatetime

from .web import wiki_summary
from .utils import num_to_fa_words

_WEEKDAYS = ["دوشنبه", "سه شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
           "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]

_DESC_FA = [("rain", "بارانی"), ("drizzle", "نم نم بارونی"),
            ("thunder", "رعد و برقی"), ("snow", "برفی"),
            ("cloud", "ابری"), ("overcast", "ابری"),
            ("clear", "صاف"), ("sunny", "افتابی"),
            ("fog", "مه الود"), ("mist", "مه الود"), ("haze", "مه الود")]


def _h_time(m, brain):
    now = datetime.datetime.now()
    return f"ساعت {num_to_fa_words(now.hour)} و {num_to_fa_words(now.minute)} دقیقه است"


def _h_date(m, brain):
    t = jdatetime.date.today()
    wd = _WEEKDAYS[datetime.date.today().weekday()]
    return f"امروز {wd}، {t.day} {_MONTHS[t.month - 1]} سال {t.year} است"


def _h_weather(m, brain):
    text = brain.raw or ""
    city = None
    mm = re.search(r"(?:هوای?|اب و هوای?)\s+(.{1,24}?)(?:\s+(?:چطوره|چنده|چیه|چی|تو|در|برای|امروز)|[؟?]|$)",
                   text)
    if mm:
        c = mm.group(1).strip()
        if c and not re.match(r"^(?:چطوره|چنده|چیه|چی|امروز|الان)", c):
            city = c
    try:
        url = (f"https://wttr.in/{urllib.parse.quote(city)}?format=j1"
               if city else "https://wttr.in/?format=j1")
        cur = requests.get(url, timeout=10).json()["current_condition"][0]
        desc = cur["weatherDesc"][0]["value"].lower()
        fa = next((fa for k, fa in _DESC_FA if k in desc), desc)
        where = f"هوای {city}" if city else "هوای منطقه شما"
        return (f"{where} {fa} است؛ دما {cur['temp_C']} درجه و "
                f"احساس واقعی حدود {cur['FeelsLikeC']} درجه")
    except Exception:
        return "سرویس آب و هوا در دسترس نیست (اینترنت لازمه)"


def _h_wiki(m, brain):
    subj = (m.group(1) or "").strip()
    subj = re.sub(r"^(?:روی|رو |درباره|در مورد|بهم|به من|بگو)\s*", "", subj)
    subj = re.sub(r"\s*(?:رو|را|تو|منو)\s*$", "", subj).strip(" .؟?،")
    if not subj or len(subj) < 2:
        return None
    summary = wiki_summary(subj)
    return summary  # None -> falls through to the LLM / web search fallback


RULES = [
    (r"ساعت چنده|ساعت چند|الان ساعت|ساعت رو بگو|چه ساعتیه", _h_time),
    (r"تاریخ چنده|تاریخ رو بگو|امروز چندمه|امروز چند شنبست|امروز چند شنبه است|روز چنده",
     _h_date),
    (r"(?:اب و هوا|هواشناسی|هوای?|درجه هوا|weather)", _h_weather),
    (r"ویکی ?پدیا\s*(.*)", _h_wiki),
    (r"(.+?)\s*(?:چیه|کیه|کیست|درباره)\s*\??$", _h_wiki),
]
