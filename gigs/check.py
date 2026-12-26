"""Try one site: python -m gigs.check pustervik [--save]

--save stores the page as a test fixture, plus the parsed events as the expected result.
The first line of the page records the date, which sites without a year in their dates need.
"""
import argparse, json, pathlib

from . import dates
from .sites import download, fetch_site, load_sites, validate

FIXTURES = pathlib.Path(__file__).resolve().parent.parent / "tests" / "fixtures"


def main():
    sites = load_sites()
    ap = argparse.ArgumentParser()
    ap.add_argument("site", choices=sites)
    ap.add_argument("--save", action="store_true")
    args = ap.parse_args()
    site = sites[args.site]
    if args.save:
        FIXTURES.mkdir(exist_ok=True)
    if hasattr(site, "fetch"):
        if args.save:
            ap.error("--save only works for sites with parse(html)")
        events = fetch_site(site)
    else:
        html = download(site.URL)
        if args.save:
            (FIXTURES / f"{args.site}.html").write_text(
                f"<!-- saved {dates.today()} -->\n{html}", "utf-8")
            # The old result does not belong to the new page, even if no events are found in it.
            (FIXTURES / f"{args.site}.json").unlink(missing_ok=True)
        events = validate(list(site.parse(html)))
        if args.save and events:
            (FIXTURES / f"{args.site}.json").write_text(
                json.dumps(events, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for e in events:
        print(e["date"], e["title"], "|", ", ".join(e["artists"]))
    print(f"{len(events)} events")


if __name__ == "__main__":
    main()
