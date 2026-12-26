import os

from ..http import get_json

NAME = "Ticketmaster"
AGGREGATOR = True
URL = "https://app.ticketmaster.com/discovery/v2/events.json"


def enabled():
    return bool(os.environ.get("TICKETMASTER_API_KEY"))


def parse(data):
    for e in data.get("_embedded", {}).get("events", []):
        emb = e.get("_embedded", {})
        venue = (emb.get("venues") or [{}])[0]
        date = e.get("dates", {}).get("start", {}).get("localDate")
        if not date:
            continue
        genres = [c.get(k, {}).get("name") for c in e.get("classifications", [])
                  for k in ("genre", "subGenre")]
        yield {
            "date": date,
            "title": e.get("name", ""),
            "artists": [a["name"] for a in emb.get("attractions", [])] or [e.get("name", "")],
            "venue": venue.get("name", ""),
            "city": venue.get("city", {}).get("name", ""),
            "url": e.get("url", ""),
            "text": " ".join(g for g in genres if g),
        }


def fetch():
    key = os.environ["TICKETMASTER_API_KEY"]
    events, page, pages = [], 0, 1
    while page < min(pages, 5):
        data = get_json(URL, {"apikey": key, "geoPoint": "u60", "radius": 50, "unit": "km",
                              "classificationName": "music", "size": 200, "page": page}, pause=0.3)
        events += parse(data)
        pages = data.get("page", {}).get("totalPages", 1)
        page += 1
    return events
