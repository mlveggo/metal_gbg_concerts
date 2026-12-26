"""One module per site. Add a file to add a site, delete it to remove one.

A site module defines NAME and either
  URL and parse(html) -> events     (the page is fetched for you), or
  fetch() -> events                 (for APIs).
It may define enabled() -> bool, for example to require an API key.

An event is a dict with date (YYYY-MM-DD), title, artists, venue, city, url and text.
gigs/text.py and gigs/dates.py have helpers for splitting titles into artists and for
dates without a year.
"""
import datetime, importlib, pkgutil

from ..http import allowed, get_text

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


def download(site):
    if not allowed(site.URL):
        raise RuntimeError("robots.txt does not allow (or could not be read for) " + site.URL)
    return get_text(site.URL)


def fetch_site(site):
    events = list(site.fetch() if hasattr(site, "fetch") else site.parse(download(site)))
    if not events:
        raise RuntimeError("no events found")
    return validate(events)
