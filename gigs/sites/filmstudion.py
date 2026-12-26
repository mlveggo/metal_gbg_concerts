from ..jsonld import parse_events

NAME = "Filmstudion"
URL = "https://www.gothenburgfilmstudios.com/filmstudion"


def parse(html):
    # TODO: the page has no schema.org events (checked 2026-12-26), so this finds
    # nothing yet. Replace with parsing of the site's own markup.
    return parse_events(html, NAME, "Göteborg", URL)
