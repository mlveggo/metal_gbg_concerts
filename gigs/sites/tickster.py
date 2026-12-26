"""Written from the API's documentation, and not yet tried with a real key."""
import datetime, os, zoneinfo

from ..http import get_json
from ..text import split_artists

NAME = "Tickster"
URL = "https://event.api.tickster.com/api/v1.0/sv/events"  # documented at developer.tickster.com
AGGREGATOR = True


def enabled():
    return bool(os.environ.get("TICKSTER_API_KEY"))


def parse(data):
    for e in data["items"]:
        # These cover several dates, which are listed separately.
        if not e["startUtc"] or e["eventHierarchyType"] in ("production", "collection"):
            continue
        start = datetime.datetime.fromisoformat(e["startUtc"])
        if not start.tzinfo:
            start = start.replace(tzinfo=datetime.timezone.utc)
        venue = e.get("venue") or {}
        yield {
            "date": start.astimezone(zoneinfo.ZoneInfo("Europe/Stockholm")).date().isoformat(),
            "title": e["name"].strip(),
            "artists": split_artists(e["name"]),
            "venue": venue.get("name") or "",
            "city": venue.get("city") or "",
            "url": e["infoUrl"],
            "text": (e.get("description") or {}).get("markdown") or "",
            "cancelled": e["state"] == "cancelled",
        }


def fetch():
    events, skip, total = [], 0, 1
    while skip < min(total, 2000):
        data = get_json(URL, {"query": "city:Göteborg", "take": 100, "skip": skip}, pause=0.3,
                        headers={"x-api-key": os.environ["TICKSTER_API_KEY"]})
        events += parse(data)
        total = data["totalItems"]
        skip += 100
    return events
