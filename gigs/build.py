import datetime, json, os, pathlib, re, zoneinfo

from . import jsonld, ticketmaster
from .classify import classify
from .http import get_json

ROOT = pathlib.Path(__file__).resolve().parent.parent
PREVIOUS = "https://mlveggo.github.io/metal_gbg_concerts/events.json"


def load(path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def dedupe(events):
    seen = {}
    for e in events:
        key = (e["date"], re.sub(r"\W", "", e["artists"][0].casefold()) if e["artists"] else e["title"])
        seen.setdefault(key, e)
    return sorted(seen.values(), key=lambda e: (e["date"], e["title"]))


def main():
    overrides = load(ROOT / "overrides.json", {})
    cache_file = ROOT / ".cache" / "tags.json"
    cache = load(cache_file, {})
    sources = {}
    if os.environ.get("TICKETMASTER_API_KEY"):
        sources["Ticketmaster"] = ticketmaster.fetch
    for s in load(ROOT / "sources.json", []):
        sources[s["venue"]] = lambda s=s: jsonld.fetch(s)
    try:
        previous = get_json(PREVIOUS)["events"]
    except Exception:
        previous = []

    today = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Stockholm")).date().isoformat()
    events, status = [], {}
    for name, fetch in sources.items():
        try:
            found = fetch()
            status[name] = f"ok ({len(found)})"
        except Exception as e:
            found = [p for p in previous if p.get("source") == name]
            status[name] = f"failed, kept {len(found)}"
            print(f"::warning title={name}::{e}")
        events += [{**f, "source": name} for f in found]

    out = []
    for e in dedupe([e for e in events if e["date"] >= today]):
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
