"""Shared parser for pages that embed schema.org Event data."""
import html as htmllib, json
from html.parser import HTMLParser

from .text import clean, split_artists


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks, self._in = [], False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in = True
            self.blocks.append("")

    def handle_data(self, data):
        if self._in:
            self.blocks[-1] += data

    def handle_endtag(self, tag):
        if tag == "script":
            self._in = False


def _walk(node):
    if isinstance(node, list):
        for n in node:
            yield from _walk(n)
    elif isinstance(node, dict):
        types = node.get("@type")
        types = types if isinstance(types, list) else [types]
        if any(str(t).endswith("Event") for t in types) and node.get("startDate"):
            yield node
        for v in node.values():
            yield from _walk(v)


def parse_events(html, venue, city, page_url):
    page = _Page()
    page.feed(html)
    events = []
    for block in page.blocks:
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for e in _walk(data):
            performers = e.get("performer") or []
            performers = performers if isinstance(performers, list) else [performers]
            names = [p.get("name") for p in performers if isinstance(p, dict) and p.get("name")]
            title = clean(str(e.get("name", "")))
            events.append({
                "date": str(e["startDate"])[:10],
                "title": title,
                "artists": names or split_artists(title),
                "venue": venue,
                "city": city,
                "url": e.get("url") or page_url,
                "text": clean(htmllib.unescape(str(e.get("description", "")))),
            })
    return events
