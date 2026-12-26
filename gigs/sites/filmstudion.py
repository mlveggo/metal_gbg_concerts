import datetime, re
from urllib.parse import urljoin

from .. import dates
from ..text import clean, split_artists

NAME = "Filmstudion"
URL = "https://www.gothenburgfilmstudios.com/filmstudion"

_HEADING = re.compile(r'<h3 class="coco-card__heading">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_TEXT = re.compile(r'<div class="coco-card__text">(.*?)</div>', re.S)
_MONTH = r"((?:jan|feb|mar|apr|ma[jy]|jun|jul|aug|sep|o[kc]t|nov|dec)[a-z]*)"
_DATE = re.compile(rf"(?:(\d+)\s*{_MONTH}?\s*[-–]\s*)?(\d+)\s*{_MONTH}", re.I)  # 8 JANUARI, 19 - 20 FEBRUARI
_GUESTS = re.compile(r"(?:special guests?|support)\s*:\s*(.+)", re.I)


def parse(html):
    events, previous = {}, dates.today()
    for card in html.split('<div class="coco-card ')[1:]:
        url, title = _HEADING.search(card).groups()
        title, text = clean(title), clean(_TEXT.search(card)[1])
        when = _DATE.search(text)
        if not when:
            print(f"{NAME}: skipped {title}, no date in the calendar")
            continue
        info = text[:when.start()].strip()
        guests = _GUESTS.search(info)
        first_day, first_month, last_day, last_month = when.groups()
        last_month = dates.month_number(last_month)
        first_month = dates.month_number(first_month) if first_month else last_month
        date = previous = dates.following(int(first_day or last_day), first_month, previous)
        last = dates.following(int(last_day), last_month, date)
        # One event per day. Festivals have a card per day too, but all with the same dates.
        while date <= last:
            events[date, url] = {
                "date": date.isoformat(),
                "title": title,
                "artists": split_artists(title) + (re.split(r"\s*[,+]\s*", guests[1]) if guests else []),
                "venue": NAME,
                "city": "Göteborg",
                "url": urljoin(URL, url),
                "text": info,
            }
            date += datetime.timedelta(days=1)
    return list(events.values())


def describe(html):
    return clean(html.split('<div class="coco-belt">', 1)[1].split('<div class="coco-page__footer')[0])
