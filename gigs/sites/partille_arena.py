import re

from .. import dates
from ..http import get_json, require_allowed
from ..text import split_artists

NAME = "Partille Arena"
URL = "https://www.partillearena.se/_api/eventlistpage/getdata"  # used by partillearena.se/event


def parse(items):
    previous = dates.today()
    for e in items:  # in date order, without a year: "5 feb." or "29 okt. - 30 okt."
        day, month = re.match(r"(\d+) (\w+)", e["EventDates"]).groups()
        previous = dates.following(int(day), dates.month_number(month), previous)
        title = e["Headline"].strip()
        yield {
            "date": previous.isoformat(),
            "title": title,
            "artists": split_artists(title),
            "venue": NAME,
            "city": "Partille",
            "url": "https://www.partillearena.se" + e["Url"],
            "text": e["Ingress"] or "",
            "cancelled": e["IsCancelled"],
        }


def fetch():
    require_allowed(URL)
    items, page, pages = [], 1, 1
    while page <= pages:
        data = get_json(URL, {"tag": "", "year": "", "month": "", "day": "", "currentPage": page})
        items += data["ResultList"]
        page, pages = page + 1, min(data["Pages"], 10)
    return list(parse(items))
