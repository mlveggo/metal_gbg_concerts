# metal_gbg_concerts

Upcoming metal gigs in the Gothenburg area, rebuilt daily by GitHub Actions.

## Setup
1. Settings → Pages → Source: **GitHub Actions**.
2. Settings → Secrets and variables → Actions: add `LASTFM_API_KEY`. `TICKETMASTER_API_KEY` is optional.
3. Actions → *Scrape and deploy* → Run workflow.

## Tuning
- `overrides.json`: `{"Band name": true}` forces metal, `false` hides.

## Sites
One file per site in `gigs/sites/`, picked up automatically. Add a file to add a site,
delete it (and its fixtures) to remove one. See `gigs/sites/__init__.py` for the interface.

    python -m gigs.check pustervik          # fetch live and print the events
    python -m gigs.check pustervik --save   # also save page and result as a test fixture

Trim the saved page to a few events, but keep its first line: it holds the date it was saved,
which the test uses as today. Check the saved `.json` against the real site before committing
it: the test only proves that the parser still gives that result. It can't notice a site
changing its layout; the daily run does that, by warning when a site returns no events.

## Local
    python -m unittest discover -s tests -t .
    python -m gigs.build && python -m http.server -d site
