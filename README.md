# metal_gbg_concerts

Upcoming metal gigs within 150 km of Gothenburg, rebuilt daily by GitHub Actions.

**See the list: <https://mlveggo.github.io/metal_gbg_concerts/>**

## The page
- Metal gigs and maybes are listed together, by date. Maybes, such as hard rock, have their titles
  in a paler italic style.
- The badge at the top says when the list was last updated, in Swedish time.
- Gigs first listed on the day of the last update are tagged "new".
- The slider sets how far from Gothenburg to look, from 25 to 150 km in a straight line, in steps of
  25. The browser remembers it. Gigs outside Gothenburg show their town and distance.
- The search box filters by band, venue or town. How each site's last update went is at the bottom.

## Updates
The list is rebuilt every day at 04:17 UTC (05:17 in winter and 06:17 in summer, Swedish time), and
after every push to `master`. It takes a few minutes.

- If a site can't be read, its gigs from the published list are kept, and the page says so.
- If the published list can't be read, the build stops and the page stays as it was.
- Lookups that fail are tried again in the next build, so a maybe can become metal, or go, a day late.

## Setup
1. Settings → Pages → Source: **GitHub Actions**.
2. Settings → Secrets and variables → Actions: `TICKSTER_API_KEY` (from
   developer.tickster.com) and `TICKETMASTER_API_KEY` are optional: those sites are skipped without them.
3. Actions → *Scrape and deploy* → Run workflow.

## Tuning
- A gig is metal if its title or description says so.
- Weaker signs, such as hard rock, stoner or hardcore, make it a maybe. So does being listed by
  MetalCentral or spelning.se.
- Wikidata then settles the maybes. If it lists any of the artists as metal, the gig is metal. If
  fewer than one in seven of the headliner's genres are near metal, the gig is left out. A headliner
  it doesn't know stays a maybe.
- Other gigs are left out. A metal band is missed if none of the sites mention its genre, so add it to
  `overrides.json`.
- Wikidata doesn't need a key. The words that count are at the top of `gigs/classify.py`.
- `overrides.json`: `{"Band name": true}` forces metal, `"maybe"` keeps it as a maybe, `false` hides.

## Sites
- Venues: Filmstudion, Got Event (Scandinavium and Ullevi), Monument 031, Musikens Hus,
  Partille Arena, Pustervik and The Abyss, and Folkets Park in Huskvarna.
- Lists that cover several venues: MetalCentral and spelning.se. Most gigs outside the Gothenburg
  area come from these two. spelning.se has a page for each town, and the ones to read are listed in
  `gigs/sites/spelning.py`. If some of those pages fail, the other towns are still updated.
- Not in use, as no key is set: Tickster and Ticketmaster. Tickster hasn't been tried with a real key.

A gig found on several sites is listed once, from the venue's own page if there is one. Two gigs
with the same artist on the same day stay apart if their towns are more than 40 km apart. Cancelled
gigs are left out.

`gigs/places.py` has the towns within 150 km and their positions. MetalCentral's gigs in other towns
are left out, so add a town there if one is missing. Denmark isn't covered.

Not included, checked in December 2026:
- Eventim, Songkick and Bandsintown: their terms forbid automated collection.
- concerts-metal.com: asks for human verification.
- Kulturlagret: its calendar refuses automated requests. Gigs it sells through Tickster should be
  included when there is a Tickster key.

### Adding a site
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

## Local
Needs Python 3.13. On Windows the build also needs time zone data: `python -m pip install tzdata`.

    python -m unittest discover -s tests -t .
    python -m gigs.build && python -m http.server -d site
