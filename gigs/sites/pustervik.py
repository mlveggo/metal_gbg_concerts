import json, re

from ..text import split_artists

NAME = "Pustervik"
URL = "https://www.pustervik.nu/kalender"

# The page is built with Next.js, which embeds the event records it was rendered from.
_CHUNK = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')
_RECORD = re.compile(r'\{"__typename":"EventRecord"')


def parse(html):
    data = "".join(json.loads(chunk) for chunk in _CHUNK.findall(html))
    events = []
    for m in _RECORD.finditer(data):
        e, _ = json.JSONDecoder().raw_decode(data, m.start())
        if e["isCancelled"]:
            continue
        title, location = " ".join(e["title"].split()), e["location"] or ""
        events.append({
            "date": e["eventDate"],
            "title": title,
            "artists": split_artists(title) + [a["name"].strip() for a in e["supportingActs"]],
            # Set for gigs held elsewhere, but sometimes just a stray number.
            "venue": location if location and not location.isdigit() else NAME,
            "city": "Göteborg",
            "url": "https://www.pustervik.nu/evenemang/" + e["slug"],
            "text": " ".join([g["name"] for g in e["genre"]] + [e["excerpt"] or ""]).strip(),
        })
    return events
