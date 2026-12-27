import datetime, difflib, json, pathlib, re, zoneinfo

from .classify import classify
from .http import get_json
from .places import close, distance
from .sites import PartlyFailed, fetch_site, is_enabled, load_sites

ROOT = pathlib.Path(__file__).resolve().parent.parent
PREVIOUS = "https://mlveggo.github.io/metal_gbg_concerts/events.json"


def load(path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def same_venue(a, b):
    a, b = (re.sub(r"^the |\W", "", v.casefold()) for v in (a, b))
    return a.startswith(b) or b.startswith(a)  # Monument, Monument 031


def names(event):
    return [re.sub(r"^the |\W", "", a.casefold()) or a for a in event["artists"]]


def share_artist(a, b):
    """Whether two lists of names have one in common, allowing for typos."""
    return any(difflib.get_close_matches(n, b, 1, 0.9) for n in a)


def dedupe(events, aggregated=()):
    """Merge events that share a date and an artist, allowing for typos, in towns close to each other.

    The first one is kept, with the text of the others added for classify. Aggregated events
    are also left out if the venue's own page has another one on that date.
    """
    by_date = {}
    for i, e in enumerate([*events, *aggregated]):
        e_names = names(e)
        for kept, kept_names in by_date.setdefault(e["date"], []):
            if share_artist(e_names, kept_names) and close(e["city"], kept["city"]):
                kept["text"] += " " + e["text"]
                kept_names += e_names
                break
        else:
            covered = i >= len(events) and any(
                o["date"] == e["date"] and same_venue(o["venue"], e["venue"]) and close(o["city"], e["city"])
                for o in events)
            if not covered:
                by_date[e["date"]].append((dict(e), e_names))
    return sorted((e for day in by_date.values() for e, _ in day), key=lambda e: (e["date"], e["title"]))


def set_added(events, previous, today):
    """Note the date each gig was first listed. The page tags those from the day of the last update."""
    for e in events:
        old = [p for p in previous if p["date"] == e["date"] and share_artist(names(e), names(p))
               and close(e["city"], p["city"])]
        if old:
            e["added"] = old[0].get("added", "")
        else:
            e["added"] = today


def keep(previous, name):
    """The published gigs of a site that failed."""
    # Their text is gone, so stand in for it to get the same verdict again.
    return [{**p, "text": "metal" if p["metal"] == "yes" else "hard rock"}
            for p in previous if p.get("source") == name]


def on_page_of(event, towns, all_towns):
    """Whether a gig can be from the page of one of these towns, which has those of smaller towns nearby too."""
    city = event["city"]
    return city in towns or city not in all_towns and any(close(city, t) for t in towns)


def main():
    overrides = load(ROOT / "overrides.json", {})
    cache_file = ROOT / ".cache" / "genres.json"
    cache = load(cache_file, {})
    previous = get_json(PREVIOUS)["events"]
    if not isinstance(previous, list):
        raise ValueError("published events must be a list")

    now = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Stockholm"))
    today = now.date().isoformat()
    own, aggregated, status = [], [], {}
    for site in filter(is_enabled, load_sites().values()):
        name = site.NAME
        try:
            found = fetch_site(site)
            status[name] = f"ok ({len(found)})"
        except PartlyFailed as e:
            kept = [p for p in keep(previous, name) if on_page_of(p, e.towns, site.URLS)]
            found = e.events + kept
            status[name] = f"ok ({len(e.events)}), {', '.join(e.towns)} failed, kept {len(kept)}"
            print(f"::warning title={name}::{e}")
        except Exception as e:
            found = keep(previous, name)
            status[name] = f"failed, kept {len(found)}"
            print(f"::warning title={name}::{e}")
        events = aggregated if getattr(site, "AGGREGATOR", False) else own
        events += [{**f, "source": name} for f in found if f["date"] >= today]

    out = []
    for e in dedupe(own, aggregated):
        if e.get("cancelled"):
            continue
        verdict = classify(e, overrides, cache)
        if verdict != "no":
            km = distance(e["city"])
            if km is None:  # still listed, whatever distance is chosen on the page
                print(f"::warning title=Unknown town::{e['city']} is not in gigs/places.py")
            out.append({**e, "metal": verdict, "km": km, "text": ""})
    set_added(out, previous, today)

    cache_file.parent.mkdir(exist_ok=True)
    cache_file.write_text(json.dumps(cache, ensure_ascii=False), "utf-8")
    (ROOT / "site" / "events.json").write_text(json.dumps(
        {"updated": now.isoformat(timespec="minutes"), "sources": status, "events": out}, ensure_ascii=False, indent=1), "utf-8")
    print(status, f"-> {len(out)} metal or maybe")


if __name__ == "__main__":
    main()
