"""Decide whether an event is 'yes', 'maybe' or 'no' metal."""
import json, re

from .http import get_json

STRONG = re.compile(r"metal(?!\s*free)|metalcore|deathcore|grindcore|\bdoom\b|\bthrash\b|\bdjent\b", re.I)
WEAK = re.compile(r"hard ?rock|hardcore|stoner|sludge|\bcrust\b|post-hardcore", re.I)
NEAR = re.compile(WEAK.pattern + "|heavy psych|progressive rock|gothic rock", re.I)


def musicbrainz_tags(artist):
    name = artist.replace("\\", " ").replace('"', " ")
    data = get_json("https://musicbrainz.org/ws/2/artist",
                    {"query": f'artist:"{name}"', "fmt": "json", "limit": 1}, pause=1.1)
    for a in data.get("artists", [])[:1]:
        if a.get("name", "").casefold() == artist.casefold():
            return [t["name"] for t in a.get("tags", []) if t.get("count", 0) > 0]
    return []


# Bands and musicians with this name, in any capitalisation, and their genres.
_WIKIDATA = """SELECT DISTINCT ?name ?genre WHERE {
  VALUES ?search { %s }
  SERVICE wikibase:mwapi {
    bd:serviceParam wikibase:api "EntitySearch"; wikibase:endpoint "www.wikidata.org";
                    mwapi:search ?search; mwapi:language "en".
    ?item wikibase:apiOutputItem mwapi:item.
  }
  { ?item wdt:P31/wdt:P279* wd:Q2088357 } UNION { ?item wdt:P106/wdt:P279* wd:Q639669 }
  ?item rdfs:label|skos:altLabel ?name; wdt:P136/rdfs:label ?genre.
  FILTER(LANG(?genre) = "en")
}"""


def _plain(name):
    return re.sub(r"^the |\W", "", name.casefold().replace("&", "and"))


def wikidata_genres(artist):
    searches = {artist, re.sub(r"\band\b", "&", artist, flags=re.I), artist.replace("&", "and")}
    query = _WIKIDATA % " ".join(json.dumps(s, ensure_ascii=False) for s in sorted(searches))
    data = get_json("https://query.wikidata.org/sparql", {"query": query, "format": "json"}, pause=1)
    return sorted({row["genre"]["value"] for row in data["results"]["bindings"]
                   if _plain(row["name"]["value"]) == _plain(artist)})


def cached(fetch, prefix=""):
    def lookup(artist, cache):
        key = prefix + artist.casefold()
        if key not in cache:
            try:
                cache[key] = fetch(artist)
            except Exception as e:  # not cached, so the next run retries
                print(f"  {fetch.__name__} failed for {artist}: {e}")
                return []
        return cache[key]
    return lookup


tags_for = cached(musicbrainz_tags)
genres_for = cached(wikidata_genres, "wikidata:")


def classify(event, overrides, cache, lookup=tags_for, genres=genres_for):
    override = {k.casefold(): v for k, v in overrides.items()}
    verdicts = [override[a.casefold()] for a in event["artists"] if a.casefold() in override]
    if verdicts:
        return "yes" if True in verdicts else "maybe" if "maybe" in verdicts else "no"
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
    if not weak:
        return "no"
    # Only for a maybe, as an unknown local band can share its name with a metal band.
    known = [genres(artist, cache) for artist in event["artists"]]
    if any(STRONG.search(g) for found in known for g in found):
        return "yes"
    # Too far from metal if hardly any genre is near it: Bryan Adams has 1 in 9, ZZ Top 1 in 6.
    # An unknown headliner stays a maybe.
    near = [bool(NEAR.search(g)) for found in known for g in found]
    return "no" if known[0] and sum(near) * 7 < len(near) else "maybe"
