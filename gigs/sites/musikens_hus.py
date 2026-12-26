import re

from ..dates import by_weekday, month_number
from ..text import clean, split_artists

NAME = "Musikens Hus"
URL = "https://www.musikenshus.se/kalender/"

_DATE = re.compile(r"<h4>\s*(\d+)\s*</h4>\s*<p>\s*(\w+)/(\w+)\s*</p>")  # <h4>09</h4><p>Jan/Lör</p>
_INFO = re.compile(r"<h2>(.*?)</h2>\s*<p>(.*?)</p>", re.S)
_LINK = re.compile(r'<a href="([^"]+)">\s*Läs mer')


def parse(html):
    events = []
    for box in html.split('<div class="cmsnycontent-box')[1:]:
        day, month, weekday = _DATE.search(box).groups()
        title, text = map(clean, _INFO.search(box).groups())
        events.append({
            "date": by_weekday(int(day), month_number(month), weekday).isoformat(),
            "title": title,
            "artists": split_artists(title),
            "venue": NAME,
            "city": "Göteborg",
            "url": _LINK.search(box)[1],
            "text": text,
        })
    return events
