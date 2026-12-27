import re
from urllib.parse import urljoin

from ..dates import by_weekday, month_number
from ..places import TOWNS
from ..text import clean, split_bill

NAME = "spelning.se"
# A town's page also lists the gigs in smaller towns nearby, such as Mölndal on Gothenburg's.
URLS = {town: f"https://www.spelning.se/{town.lower().translate(str.maketrans('åäö', 'aao'))}/metal" for town in (
    "Göteborg", "Kungälv", "Kungsbacka", "Alingsås", "Borås", "Trollhättan", "Varberg", "Uddevalla",
    "Vänersborg", "Falkenberg", "Lidköping", "Halmstad", "Jönköping", "Skövde", "Värnamo", "Strömstad")}
URL = URLS["Göteborg"]
AGGREGATOR = True

# A heading for each day, such as "fre 8 jan", then a card for each gig. A festival gets one
# card, on its first day: "The Abyss Festival (19–20 feb)".
_ITEM = re.compile(
    r'<span class="inline-block [^"]*">[^<]*?(?P<weekday>\w+) (?P<day>\d+) (?P<month>\w+)</span>'
    r'|<a href="(?P<url>/(?:konsert|festival)/[^"]+)"[^>]*>(?P<card>.*?)</a>', re.S)
_CARD = re.compile(
    r'<span class="truncate font-medium">(?P<title>.*?)</span>'
    r'.*?<span class="min-w-0 truncate">(?P<venue>.*?)</span>'
    r'(?:\s|<!--.*?-->)*(?:<span class="[^"]*">, (?P<town>[^<]+)</span>)?', re.S)  # if not the page's town
_TOWN = re.compile(r"<title>Metal i ([^<(]+)")  # the next page adds "(sida 2)"
_NEXT = re.compile(r'<a href="([^"]+)"[^>]* rel="next"')


def parse(html):
    page_town = clean(_TOWN.search(html)[1])
    events, date = [], None
    for m in _ITEM.finditer(html):
        if m["day"]:
            date = by_weekday(int(m["day"]), month_number(m["month"]), m["weekday"])
            continue
        card = _CARD.search(m["card"])
        if not card:  # the box of recommended festivals
            continue
        venue, town = clean(card["venue"]), clean(card["town"] or "")
        if venue in TOWNS:  # the card has the town in place of an unknown venue
            town = venue
        elif town and town not in TOWNS:  # no distance to it, so go by the page's town
            venue, town = f"{venue}, {town}", ""
        title = re.sub(r"\s+\d+/\d+$", "", clean(card["title"]))
        events.append({
            "date": date.isoformat(),
            "title": title,
            "artists": split_bill(title),
            "venue": venue,
            "city": town or page_town,
            "url": urljoin(URL, m["url"]),
            "text": "hard rock",  # the page covers both, so this is a maybe
        })
    return events


def next_page(html):
    link = _NEXT.search(html)
    return link and urljoin(URL, link[1])
