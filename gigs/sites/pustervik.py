from ..jsonld import parse_events

NAME = "Pustervik"
URL = "https://www.pustervik.nu/kalender"


def parse(html):
    # TODO: the start page had no schema.org events and the calendar page is unchecked,
    # so this probably finds nothing. Replace with parsing of the site's own markup.
    return parse_events(html, NAME, "Göteborg", URL)
