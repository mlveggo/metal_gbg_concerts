# metal_gbg_concerts

Upcoming metal gigs in the Gothenburg area, rebuilt daily by GitHub Actions.

## Setup
1. Settings → Pages → Source: **GitHub Actions**.
2. Settings → Secrets and variables → Actions: add `LASTFM_API_KEY`. `TICKETMASTER_API_KEY` is optional.
3. Actions → *Scrape and deploy* → Run workflow.

## Tuning
- `overrides.json`: `{"Band name": true}` forces metal, `false` hides.
- `sources.json`: venue pages with schema.org event data. The listed URLs are **not yet verified**;
  check the run's warnings, and each site's terms.

## Local
    python -m unittest discover -s tests -t .
    python -m gigs.build && python -m http.server -d site
