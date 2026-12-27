# metal_gbg_concerts

Upcoming metal gigs in the Gothenburg area, rebuilt daily by GitHub Actions.

**See the list: <https://mlveggo.github.io/metal_gbg_concerts/>**

## Setup
1. Settings → Pages → Source: **GitHub Actions**.
2. Settings → Secrets and variables → Actions: `TICKSTER_API_KEY` (from
   developer.tickster.com) and `TICKETMASTER_API_KEY` are optional: those sites are skipped without them.
3. Actions → *Scrape and deploy* → Run workflow.

## Tuning
- A gig is metal if its title or description says so, or if the artist's tags on MusicBrainz do.
  Weaker signs, such as hard rock, make it a maybe. A maybe becomes metal if Wikidata lists the
  artist as metal, and is left out if hardly any of the genres there are near metal. Neither
  service needs a key.
- `overrides.json`: `{"Band name": true}` forces metal, `"maybe"` keeps it as a maybe, `false` hides.

## Sites
One file per site in `gigs/sites/`, picked up automatically. Add a file to add a site,
delete it (and its fixtures) to remove one. See `gigs/sites/__init__.py` for the interface.

    python -m gigs.check pustervik          # fetch live and print the events
    python -m gigs.check pustervik --save   # also save page and result as a test fixture

Trim the saved page to a few events, but keep its first line: it holds the date it was saved,
which the test uses as today. Check the saved `.json` against the real site before committing
it: the test only proves that the parser still gives that result. It can't notice a site
changing its layout; the daily run does that, by warning when a site returns no events.

`--save` is for sites that are web pages. The ones that use an API (Got Event, Partille Arena,
Tickster, Ticketmaster) are tested with small samples in `tests/test_gigs.py`.

A gig found on several sites is listed once, from the venue's own page if there is one.
MetalCentral and spelning.se cover venues without a file of their own, and their lists also
help recognise metal: what they list is a maybe, unless Wikidata says otherwise.

Left out, checked in December 2026:
- Eventim, Songkick and Bandsintown: their terms forbid automated collection.
- concerts-metal.com: asks for human verification.
- Kulturlagret: its calendar refuses automated requests. Gigs it sells through Tickster should be
  included when there is a Tickster key.

## Local
    python -m unittest discover -s tests -t .
    python -m gigs.build && python -m http.server -d site
