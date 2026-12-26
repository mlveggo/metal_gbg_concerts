import datetime, unittest
from unittest import mock

from gigs import dates, jsonld
from gigs.build import dedupe
from gigs.classify import classify
from gigs.sites import ticketmaster, validate
from gigs.text import split_artists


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

    def test_split_artists(self):
        for title, artists in {
            "A + B | C x D": ["A", "B", "C", "D"],
            "A + Support Spring!+ B": ["A", "Spring!", "B"],
            "A (UK) + support: B (solo)": ["A", "B"],
            "A feat. B - SLUTSÅLT": ["A", "B"],
            "City Saints + support (Fred)": ["City Saints"],
            "Axel & Max": ["Axel & Max"],
            "": [""],
        }.items():
            with self.subTest(title=title):
                self.assertEqual(split_artists(title), artists)

    def test_dates_without_year(self):
        day = datetime.date
        with mock.patch("gigs.dates.today", return_value=day(2026, 12, 26)):
            self.assertEqual(dates.by_weekday(21, 12, "Mån"), day(2026, 12, 21))
            self.assertEqual(dates.by_weekday(5, 1, "Tis"), day(2027, 1, 5))
        self.assertEqual(dates.following(25, 12, day(2026, 12, 26)), day(2026, 12, 25))
        self.assertEqual(dates.following(8, 1, day(2026, 12, 26)), day(2027, 1, 8))
        self.assertEqual(dates.following(24, 11, day(2027, 5, 4)), day(2027, 11, 24))
        self.assertEqual(dates.following(29, 2, day(2027, 1, 1)), day(2028, 2, 29))
        self.assertEqual([dates.month_number(m) for m in ("MAJ", "May", "OKTOBER", "Oct")], [5, 5, 10, 10])

    def test_dedupe(self):
        self.assertEqual(len(dedupe([event(["A B"]), event(["a-b"])])), 1)


if __name__ == "__main__":
    unittest.main()
