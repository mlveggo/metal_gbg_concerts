"""One module per site. Add a file to add a site, delete it to remove one.

A site module defines NAME and either
  URL and parse(html) -> events     (the page is fetched for you, and the following ones
                                     too if you define next_page(html) -> url or None,
                                     and the pages in URLS instead if you define that), or
  fetch() -> events                 (for APIs).
It may define enabled() -> bool, for example to require an API key, and AGGREGATOR = True if
it lists gigs for several venues: when a gig is also on the venue's own page, that one is used.

If the list says too little about the music, describe(html) -> text can return the description
from an event's own page. The page at the event's url is then fetched for you.

An event is a dict with date (YYYY-MM-DD), title, artists, venue, city, url and text.
text is only used to recognise metal. "cancelled": True is optional, and also hides the gig
if another site still lists it.
gigs/text.py and gigs/dates.py have helpers for splitting titles into artists and for
dates without a year.
"""
import datetime, importlib, pkgutil, time

from .. import dates
from ..http import get_text, require_allowed

FIELDS = {"date", "title", "artists", "venue", "city", "url", "text"}


def load_sites():
    names = sorted(m.name for m in pkgutil.iter_modules(__path__))
    return {n: importlib.import_module(f"{__name__}.{n}") for n in names}


def is_enabled(site):
    return not hasattr(site, "enabled") or site.enabled()


def validate(events):
    for e in events:
        missing = FIELDS - e.keys()
        if missing or not e["title"] or not e["artists"]:
            raise ValueError(f"incomplete event, missing {sorted(missing) or 'title/artists'}: {e}")
        if datetime.date.fromisoformat(e["date"]).isoformat() != e["date"]:
            raise ValueError(f"date is not YYYY-MM-DD: {e}")
    return events


def download(url):
    require_allowed(url)
    return get_text(url)


def parse_pages(site):
    urls = list(getattr(site, "URLS", [site.URL]))
    while urls:
        html = download(urls.pop(0))
        yield from site.parse(html)
        url = site.next_page(html) if hasattr(site, "next_page") else None
        if url:
            urls.insert(0, url)
        if urls:
            time.sleep(1)


def fetch_site(site):
    events = list(site.fetch() if hasattr(site, "fetch") else parse_pages(site))
    if not events:
        raise RuntimeError("no events found")
    validate(events)
    if hasattr(site, "describe"):
        add_descriptions(site, [e for e in events if e["date"] >= dates.today().isoformat()])
    return events


def add_descriptions(site, events):
    pages = {}
    for e in events:
        url = e["url"]
        if url not in pages:
            time.sleep(1)
            try:
                pages[url] = site.describe(download(url))
            except (OSError, RuntimeError, IndexError) as error:  # the gig itself is still worth listing
                print(f"{site.NAME}: no description for {e['title']}: {error}")
                pages[url] = ""
        e["text"] = f"{e['text']} {pages[url]}".strip()
