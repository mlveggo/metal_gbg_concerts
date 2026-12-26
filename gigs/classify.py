"""Decide whether an event is 'yes', 'maybe' or 'no' metal."""
import os, re

from .http import get_json

STRONG = re.compile(r"metal(?!\s*free)|metalcore|deathcore|grindcore|\bdoom\b|\bthrash\b|\bdjent\b", re.I)
WEAK = re.compile(r"hard ?rock|hardcore|stoner|sludge|\bcrust\b|post-hardcore", re.I)


def lastfm_tags(artist):
    key = os.environ.get("LASTFM_API_KEY")
    if not key:
        return []
    data = get_json("https://ws.audioscrobbler.com/2.0/", {
        "method": "artist.gettoptags", "artist": artist, "autocorrect": 1,
        "api_key": key, "format": "json"}, pause=0.25)
    if "error" in data and data["error"] != 6:  # 6 = unknown artist
        raise RuntimeError(data.get("message", "Last.fm error"))
    return [t["name"] for t in data.get("toptags", {}).get("tag", []) if int(t.get("count", 0)) >= 20]


def musicbrainz_tags(artist):
    name = artist.replace("\\", " ").replace('"', " ")
    data = get_json("https://musicbrainz.org/ws/2/artist",
                    {"query": f'artist:"{name}"', "fmt": "json", "limit": 1}, pause=1.1)
    for a in data.get("artists", [])[:1]:
        if a.get("name", "").casefold() == artist.casefold():
            return [t["name"] for t in a.get("tags", []) if t.get("count", 0) > 0]
    return []


def tags_for(artist, cache):
    key = artist.casefold()
    if key not in cache:
        try:
            cache[key] = lastfm_tags(artist) or musicbrainz_tags(artist)
        except Exception as e:  # not cached, so the next run retries
            print(f"  tag lookup failed for {artist}: {e}")
            return []
    return cache[key]


def classify(event, overrides, cache, lookup=tags_for):
    override = {k.casefold(): v for k, v in overrides.items()}
    verdicts = [override[a.casefold()] for a in event["artists"] if a.casefold() in override]
    if verdicts:
        return "yes" if any(verdicts) else "no"
    text = event["title"] + " " + event["text"]
    if STRONG.search(text):
        return "yes"
    weak = bool(WEAK.search(text))
    for artist in event["artists"]:
        tags = lookup(artist, cache)[:8]
        # Two metal tags, or a metal top tag, so one stray tag is not enough.
        hits = [i for i, t in enumerate(tags) if STRONG.search(t)]
        if len(hits) >= 2 or (hits and hits[0] == 0):
            return "yes"
        weak = weak or bool(hits) or any(WEAK.search(t) for t in tags)
    return "maybe" if weak else "no"
