"""Generic venue scraper for pages that embed schema.org Event data."""
import json, re
from html.parser import HTMLParser

from .http import allowed, get_text


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks, self.feeds, self._in = [], [], False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        kind = a.get("type") or ""
        if tag == "script" and kind == "application/ld+json":
            self._in = True
            self.blocks.append("")
        elif tag == "link" and re.search("rss|atom|calendar", kind):
            self.feeds.append(a.get("href"))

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


def parse(html, venue, city, page_url):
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
            title = str(e.get("name", ""))
            events.append({
                "date": str(e["startDate"])[:10],
                "title": title,
                "artists": names or [t for t in re.split(r"\s+[+|/]\s+", title) if t],
                "venue": venue,
                "city": city,
                "url": e.get("url") or page_url,
                "text": str(e.get("description", "")),
            })
    return events, page.feeds


def fetch(source):
    url = source["url"]
    if not allowed(url):
        raise RuntimeError("robots.txt does not allow " + url)
    events, feeds = parse(get_text(url), source["venue"], source["city"], url)
    if not events:
        raise RuntimeError(f"no schema.org events at {url}; feeds found: {feeds or 'none'}")
    return events
