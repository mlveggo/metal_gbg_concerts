import re
from urllib.parse import urljoin

from ..dates import by_weekday, month_number
from ..text import clean, split_bill

NAME = "spelning.se"
URL = "https://www.spelning.se/goteborg/metal"
AGGREGATOR = True

# A heading for each day, such as "fre 8 jan", then a card for each gig. A festival gets one
# card, on its first day: "The Abyss Festival (19–20 feb)".
_ITEM = re.compile(
    r'<span class="inline-block [^"]*">[^<]*?(?P<weekday>\w+) (?P<day>\d+) (?P<month>\w+)</span>'
    r'|<a href="(?P<url>/(?:konsert|festival)/[^"]+)"[^>]*>(?P<card>.*?)</a>', re.S)
_CARD = re.compile(
    r'<span class="truncate font-medium">(?P<title>.*?)</span>'
    r'.*?<span class="min-w-0 truncate">(?P<venue>.*?)</span>', re.S)
_NEXT = re.compile(r'<a href="([^"]+)"[^>]* rel="next"')


def parse(html):
    events, date = [], None
    for m in _ITEM.finditer(html):
        if m["day"]:
            date = by_weekday(int(m["day"]), month_number(m["month"]), m["weekday"])
            continue
        card = _CARD.search(m["card"])
        if not card:  # the box of recommended festivals
            continue
        title = re.sub(r"\s+\d+/\d+$", "", clean(card["title"]))
        events.append({
            "date": date.isoformat(),
            "title": title,
            "artists": split_bill(title),
            "venue": clean(card["venue"]),
            "city": "Göteborg",
            "url": urljoin(URL, m["url"]),
            "text": "hard rock",  # the page covers both, so this is at least a maybe
        })
    return events


def next_page(html):
    link = _NEXT.search(html)
    return link and urljoin(URL, link[1])
