import datetime, difflib, json, pathlib, re, zoneinfo

from .classify import classify
from .http import get_json
from .sites import fetch_site, is_enabled, load_sites

ROOT = pathlib.Path(__file__).resolve().parent.parent
PREVIOUS = "https://mlveggo.github.io/metal_gbg_concerts/events.json"


def load(path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def same_venue(a, b):
    a, b = (re.sub(r"^the |\W", "", v.casefold()) for v in (a, b))
    return a.startswith(b) or b.startswith(a)  # Monument, Monument 031


def dedupe(events, aggregated=()):
    """Merge events that share a date and an artist, allowing for typos.

    The first one is kept, with the text of the others added for classify. Aggregated events
    are also left out if the venue's own page has another one on that date.
    """
    by_date = {}
    for i, e in enumerate([*events, *aggregated]):
        names = [re.sub(r"^the |\W", "", a.casefold()) or a for a in e["artists"]]
        for kept, kept_names in by_date.setdefault(e["date"], []):
            if any(difflib.get_close_matches(n, kept_names, 1, 0.9) for n in names):
                kept["text"] += " " + e["text"]
                kept_names += names
                break
        else:
            covered = i >= len(events) and any(
                o["date"] == e["date"] and same_venue(o["venue"], e["venue"]) for o in events)
            if not covered:
                by_date[e["date"]].append((dict(e), names))
    return sorted((e for day in by_date.values() for e, _ in day), key=lambda e: (e["date"], e["title"]))


def main():
    overrides = load(ROOT / "overrides.json", {})
    cache_file = ROOT / ".cache" / "tags.json"
    cache = load(cache_file, {})
    try:
        previous = get_json(PREVIOUS)["events"]
    except Exception:
        previous = []

    today = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Stockholm")).date().isoformat()
    own, aggregated, status = [], [], {}
    for site in filter(is_enabled, load_sites().values()):
        name = site.NAME
        try:
            found = fetch_site(site)
            status[name] = f"ok ({len(found)})"
        except Exception as e:
            # Their text is gone, so stand in for it to get the same verdict again.
            found = [{**p, "text": "metal" if p["metal"] == "yes" else "hard rock"}
                     for p in previous if p.get("source") == name]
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
            out.append({**e, "metal": verdict, "text": ""})

    cache_file.parent.mkdir(exist_ok=True)
    cache_file.write_text(json.dumps(cache, ensure_ascii=False), "utf-8")
    (ROOT / "site" / "events.json").write_text(json.dumps(
        {"updated": today, "sources": status, "events": out}, ensure_ascii=False, indent=1), "utf-8")
    print(status, f"-> {len(out)} metal or maybe")


if __name__ == "__main__":
    main()
