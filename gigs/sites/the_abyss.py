import re

from ..text import clean, split_artists

NAME = "The Abyss"
URL = "https://theabyss.se/event/?typ=live"  # leaves out the weekly karaoke

_ROW = re.compile(r'<a class="event-open" href="([^"]+)".*?datetime="([^"]+)".*?<h3>(.*?)</h3>', re.S)


def parse(html):
    events = []
    for url, date, title in _ROW.findall(html):
        title = clean(title)
        events.append({
            "date": date[:10],
            "title": title,
            "artists": split_artists(title),
            "venue": NAME,
            "city": "Göteborg",
            "url": url,
            "text": "",
        })
    return events


def describe(html):
    return clean(html.split('<div class="detail-content')[1].split(">", 1)[1].split("<aside")[0])
