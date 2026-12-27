import datetime, re

from ..dates import month_number
from ..text import clean, split_artists

NAME = "Huskvarna Folkets Park"
URL = "https://huskvarnafolketspark.se/kalender/"

# The page has every gig twice. Only the list of the newest ones has the year.
_CARD = re.compile(
    r'[^>]*>\s*(?P<day>\d+) (?P<month>\w+)[^<]*? (?P<year>\d{4})\s*</span>'
    r'.*?<a href="(?P<url>[^"]+)".*?<h2[^>]*>(?P<title>.*?)</h2>(?P<rest>.*?)</a>', re.S)


def parse(html):
    events = []
    for m in map(_CARD.match, html.split('<span class="font-bold')[1:]):
        if not m:
            continue
        title, rest = clean(m["title"]), clean(m["rest"])
        elmia = "Elmia" in rest  # some gigs are at the arena in Jönköping
        events.append({
            "date": datetime.date(int(m["year"]), month_number(m["month"]), int(m["day"])).isoformat(),
            "title": title,
            "artists": split_artists(title),
            "venue": "Elmia" if elmia else "Folkets Park",
            "city": "Jönköping" if elmia else "Huskvarna",
            "url": m["url"],
            "text": "",
            "cancelled": "inställ" in f"{title} {rest}".casefold(),
        })
    return sorted(events, key=lambda e: e["date"])


def describe(html):
    return clean(html.split('<div class="prose', 1)[1].split(">", 1)[1].split("<section")[0])
