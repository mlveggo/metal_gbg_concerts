"""The city's arenas, such as Scandinavium and Ullevi."""
from ..http import get_json, require_allowed
from ..text import split_artists

NAME = "Got Event"
URL = "https://gotevent.se/api/v2/event/GetEventsTeasers"  # used by gotevent.se/evenemang


def parse(data):
    for e in data["teaserCards"]["$values"]:
        title = e["title"].strip()
        yield {
            "date": e["eventStartDate"][:10],
            "title": title,
            "artists": split_artists(title),
            "venue": e["arena"],
            "city": e["arenaInfo"]["city"],
            "url": "https://gotevent.se" + e["toPageUrl"]["url"],
            "text": e["shortBody"] or "",
        }


def fetch():
    require_allowed(URL)
    return list(parse(get_json(URL, body={
        "categories": ["Musik och underhållning"], "arenas": [], "dates": [], "searchWord": "",
        "skip": 0, "take": 200})))
