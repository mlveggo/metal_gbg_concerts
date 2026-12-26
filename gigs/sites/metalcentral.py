import re

from ..text import clean, split_artists

NAME = "MetalCentral"
URL = "https://metalcentral.net/kommande-konserter"
AGGREGATOR = True

AREA = {"Göteborg", "Partille", "Mölndal", "Mölnlycke", "Kungälv", "Kungsbacka", "Lerum"}
_GIG = re.compile(r"(\d\d)/(\d\d) - (.+) - ([^,]+), (.+)")  # 12/03 - Kamelot (Cyhra) - Göteborg, Filmstudion


def parse(html):
    """A list of rock and metal gigs in all of Sweden, under a heading for each year."""
    events, year = [], None
    for line in map(clean, re.split(r"<br\s*/?>|</(?:p|h\d|div|li)>", html)):
        if re.fullmatch(r"20\d\d", line):
            year = line
        gig = _GIG.search(line)
        if not gig or gig[4] not in AREA:
            continue
        day, month, title, city, venue = gig.groups()
        support = re.search(r"\(([^)]+)\)$", title)
        names = re.sub(r"\s*m\.\s?fl\.", "", support[1]).split(", ") if support else []
        events.append({
            "date": f"{year}-{month}-{day}",
            "title": title,
            "artists": split_artists(title) + names,
            "venue": venue,
            "city": city,
            "url": URL,
            "text": "hard rock",  # so at least a maybe, as not everything listed is metal
        })
    return events
