import re

from ..jsonld import parse_events
from ..text import split_bill

NAME = "Monument 031"
URL = "https://www.monument031.com/calendar/"


def parse(html):
    events = parse_events(html, NAME, "Göteborg", URL)
    for e in events:
        e["title"] = re.sub(r"\s+\d+/\d+$", "", e["title"])  # Taake & Svartkonst 4/2
        e["artists"] = split_bill(e["title"])
    return events
