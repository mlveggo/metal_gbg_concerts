"""Decide whether an event is 'yes', 'maybe' or 'no' metal."""
import json, re

from .http import get_json

STRONG = re.compile(r"metal(?!\s*free)|metalcore|deathcore|grindcore|\bdoom\b|\bthrash\b|\bdjent\b", re.I)
WEAK = re.compile(r"h[aå]rd ?rock|hardcore|stoner|sludge|\bcrust\b|post-hardcore", re.I)
NEAR = re.compile(WEAK.pattern + "|heavy psych|progressive rock|gothic rock", re.I)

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


def genres_for(artist, cache):
    key = artist.casefold()
    if key not in cache:
        try:
            cache[key] = wikidata_genres(artist)
        except Exception as e:  # not cached, so the next run retries
            print(f"  no genres for {artist}: {e}")
            return []
    return cache[key]


def classify(event, overrides, cache, genres=genres_for):
    override = {k.casefold(): v for k, v in overrides.items()}
    verdicts = [override[a.casefold()] for a in event["artists"] if a.casefold() in override]
    if verdicts:
        return "yes" if True in verdicts else "maybe" if "maybe" in verdicts else "no"
    text = event["title"] + " " + event["text"]
    if STRONG.search(text):
        return "yes"
    if not WEAK.search(text):
        return "no"
    # Only for a maybe, as an unknown local band can share its name with a metal band.
    known = [genres(artist, cache) for artist in event["artists"]]
    if any(STRONG.search(g) for found in known for g in found):
        return "yes"
    # Too far from metal if hardly any of the headliner's genres are near it: Bryan Adams has
    # 1 in 9, ZZ Top 1 in 6. An unknown headliner stays a maybe.
    near = [bool(NEAR.search(g)) for g in known[0]]
    return "no" if sum(near) * 7 < len(near) else "maybe"
