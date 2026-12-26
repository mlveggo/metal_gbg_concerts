import unittest

from gigs import jsonld
from gigs.build import dedupe
from gigs.classify import classify
from gigs.sites import ticketmaster, validate


def event(artists, title="", text=""):
    return {"date": "2027-01-01", "title": title, "artists": artists, "text": text}


class Tests(unittest.TestCase):
    def check(self, e, tags=(), overrides={}):
        return classify(e, overrides, {}, lookup=lambda a, c: list(tags))

    def test_classify(self):
        self.assertEqual(self.check(event(["A"]), ["death metal", "swedish"]), "yes")
        self.assertEqual(self.check(event(["A"]), ["pop", "metal"]), "maybe")
        self.assertEqual(self.check(event(["A"]), ["pop"]), "no")
        self.assertEqual(self.check(event(["A"], text="Doom night")), "yes")
        self.assertEqual(self.check(event(["A"]), ["metal"], {"a": False}), "no")

    def test_jsonld(self):
        html = ('<script type="application/ld+json">{"@graph":[{"@type":"MusicEvent",'
                '"name":"A + B","startDate":"2027-02-03T19:00"}]}</script>')
        events = jsonld.parse_events(html, "V", "Göteborg", "https://example.org")
        validate(events)
        self.assertEqual(events[0]["artists"], ["A", "B"])
        self.assertEqual(events[0]["date"], "2027-02-03")

    def test_ticketmaster(self):
        data = {"_embedded": {"events": [{"name": "X", "dates": {"start": {"localDate": "2027-01-02"}}}]}}
        self.assertEqual(next(ticketmaster.parse(data))["artists"], ["X"])

    def test_dedupe(self):
        self.assertEqual(len(dedupe([event(["A B"]), event(["a-b"])])), 1)


if __name__ == "__main__":
    unittest.main()
