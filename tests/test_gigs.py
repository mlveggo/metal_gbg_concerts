import datetime, json, pathlib, tempfile, unittest
from unittest import mock

from gigs import build, check, dates, jsonld
from gigs.build import dedupe, set_added
from gigs.classify import classify, genres_for, wikidata_genres
from gigs.places import TOWNS, close, distance
from gigs.sites import (PartlyFailed, fetch_site, filmstudion, gotevent, partille_arena, spelning, the_abyss,
                        ticketmaster, tickster, validate)
from gigs.text import split_artists, split_bill


def event(artists, title="", text="", venue="V", city="Göteborg"):
    return {"date": "2027-01-01", "title": title, "artists": artists, "text": text, "venue": venue, "city": city}


class Tests(unittest.TestCase):
    def check(self, e, tags=(), overrides={}, genres=()):
        return classify(e, overrides, {}, lookup=lambda a, c: list(tags), genres=lambda a, c: list(genres))

    def test_classify(self):
        self.assertEqual(self.check(event(["A"]), ["death metal", "swedish"]), "yes")
        self.assertEqual(self.check(event(["A"]), ["pop", "metal"]), "maybe")
        self.assertEqual(self.check(event(["A"]), ["pop"]), "no")
        self.assertEqual(self.check(event(["A"], text="Doom night")), "yes")
        self.assertEqual(self.check(event(["A"]), ["metal"], {"a": False}), "no")
        self.assertEqual(self.check(event(["A"], text="hard rock"), genres=["power metal"]), "yes")
        self.assertEqual(self.check(event(["A"], text="hard rock"), genres=["hard rock"]), "maybe")
        self.assertEqual(self.check(event(["A"], text="indie"), genres=["power metal"]), "no")
        self.assertEqual(self.check(event(["A"]), overrides={"a": "maybe"}), "maybe")

    def test_too_far_from_metal(self):
        def check(*genres):
            known = dict(zip("AB", genres))
            return classify(event(list(known), text="hard rock"), {}, {},
                            lookup=lambda a, c: [], genres=lambda a, c: known[a])
        self.assertEqual(check(["pop-punk"]), "no")
        self.assertEqual(check(["pop rock"] * 8 + ["hard rock"]), "no")
        self.assertEqual(check(["blues rock"] * 5 + ["hard rock"]), "maybe")
        self.assertEqual(check(["progressive rock"]), "maybe")
        self.assertEqual(check([]), "maybe")
        self.assertEqual(check([], ["pop rock"]), "maybe")  # nothing known about the headliner
        self.assertEqual(check(["pop rock"], []), "no")
        self.assertEqual(check(["hard rock"], ["pop rock"] * 7), "maybe")  # only the headliner counts
        self.assertEqual(check(["pop rock"], ["hard rock"]), "no")
        self.assertEqual(check(["pop rock"], ["doom metal"]), "yes")

    def test_wikidata(self):
        def row(name, genre):
            return {"name": {"value": name}, "genre": {"value": genre}}
        rows = [row("HammerFall", "power metal"), row("HammerFall", "epic metal"), row("Hammerfall Tribute", "pop")]
        with mock.patch("gigs.classify.get_json", return_value={"results": {"bindings": rows}}) as get:
            self.assertEqual(wikidata_genres("Hammerfall"), ["epic metal", "power metal"])
            wikidata_genres('A "B" and C')
        self.assertIn(r'"A \"B\" & C" "A \"B\" and C"', get.call_args.args[1]["query"])
        cache = {}
        with mock.patch("gigs.classify.get_json", side_effect=OSError), mock.patch("builtins.print"):
            self.assertEqual(genres_for("A", cache), [])
        self.assertEqual(cache, {})  # so the next build tries again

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

    def test_tickster(self):
        def item(**fields):
            return {"name": "A + B", "startUtc": "2027-01-02T18:00:00Z", "state": "releasedForSale",
                    "eventHierarchyType": "event", "infoUrl": "https://example.org",
                    "description": {"markdown": "Doom"}, "venue": {"name": "V", "city": "Göteborg"}, **fields}
        events = validate(list(tickster.parse({"items": [
            item(),
            item(startUtc="2027-01-02T23:30:00", state="cancelled"),  # half past midnight in Sweden
            item(eventHierarchyType="production"),
            item(startUtc=None),
        ]})))
        self.assertEqual([(e["date"], e["cancelled"]) for e in events], [("2027-01-02", False), ("2027-01-03", True)])
        self.assertEqual((events[0]["artists"], events[0]["venue"], events[0]["text"]), (["A", "B"], "V", "Doom"))

    def test_gotevent(self):
        events = validate(list(gotevent.parse({"teaserCards": {"$values": [{
            "title": "Heilung", "eventStartDate": "2027-11-12T19:30:00.0000000", "arena": "Scandinavium",
            "arenaInfo": {"city": "Göteborg"}, "toPageUrl": {"url": "/evenemang/heilung/"}, "shortBody": None}]}})))
        self.assertEqual(events, [{
            "date": "2027-11-12", "title": "Heilung", "artists": ["Heilung"], "venue": "Scandinavium",
            "city": "Göteborg", "url": "https://gotevent.se/evenemang/heilung/", "text": ""}])

    def test_partille_arena(self):
        def item(title, dates, cancelled=False):
            return {"Headline": title, "EventDates": dates, "IsCancelled": cancelled, "Url": "/event/x/", "Ingress": None}
        with mock.patch("gigs.dates.today", return_value=datetime.date(2026, 12, 26)):
            events = validate(list(partille_arena.parse([
                item("Megaloppis", "26 dec."),
                item("Manowar", "15 mars - 14 mars"),  # as on the site
                item("The Human League", "9 juni", True),
                item("Viking - A Live Action Musical", "29 jan."),
            ])))
        self.assertEqual([e["date"] for e in events], ["2026-12-26", "2027-03-15", "2027-06-09", "2028-01-29"])
        self.assertEqual([e["cancelled"] for e in events], [False, False, True, False])

    def test_descriptions(self):
        self.assertEqual(the_abyss.describe(
            '<div class="detail-content content-page"><p>Doom <b>&amp;</b> gloom</p></div>'
            '<aside class="related">Metal</aside>'), "Doom & gloom")
        self.assertEqual(filmstudion.describe(
            '<div class="coco-belt"><p>Doom</p></div><div class="coco-page__footer"><div class="coco-belt">Metal'), "Doom")

    def test_fetch_follows_pages_and_descriptions(self):
        def row(name, date):
            return (f'<article class="event-row"><a class="event-open" href="https://x/{name}">'
                    f'<time datetime="{date}"></time><h3>{name}</h3></a></article>')
        pages = {the_abyss.URL: row("Old", "2026-12-25") + row("A", "2027-01-01") + row("Gone", "2027-01-02"),
                 "https://x/A": '<div class="detail-content">Doom</div><aside>', "https://x/Gone": "moved"}
        with (mock.patch("gigs.dates.today", return_value=datetime.date(2026, 12, 26)), mock.patch("time.sleep"),
              mock.patch("builtins.print"), mock.patch("gigs.sites.download", side_effect=pages.__getitem__)):
            self.assertEqual([e["text"] for e in fetch_site(the_abyss)], ["", "Doom", ""])

    def fetch_towns(self, pages, towns):
        with (mock.patch("gigs.dates.today", return_value=datetime.date(2026, 12, 26)), mock.patch("time.sleep"),
              mock.patch.object(spelning, "URLS", {t: spelning.URLS[t] for t in towns}),
              mock.patch("gigs.sites.download", side_effect=lambda url: pages[url])):
            return fetch_site(spelning)

    def test_towns(self):
        def page(town, day, venue="V", more="", link=""):
            return (f'<title>Metal i {town}</title><span class="inline-block x">{day}</span><a href="/konsert/a">'
                    f'<span class="truncate font-medium">A</span><span class="min-w-0 truncate">{venue}</span>{more}</a>{link}')
        goteborg, boras, varberg = (spelning.URLS[t] for t in ("Göteborg", "Borås", "Varberg"))
        self.assertEqual(goteborg, "https://www.spelning.se/goteborg/metal")
        self.assertEqual(boras, "https://www.spelning.se/boras/metal")
        pages = {
            goteborg: page("Göteborg", "fre 8 jan", link='<a href="/goteborg/metal?page=2" rel="next">'),
            goteborg + "?page=2": page("Göteborg (sida 2)", "lör 9 jan", more='<!----> <span class="shrink-0">, Mölndal</span>',
                                       link='<a href="/goteborg/metal" rel="prev">'),
            boras: page("Borås", "sön 10 jan"),
            varberg: page("Varberg", "sön 10 jan", venue="Veddige")  # the venue isn't known
            + page("Varberg", "mån 11 jan", more='<span class="shrink-0">, Småby</span>'),
        }
        towns = ["Göteborg", "Borås", "Varberg"]
        events = [("2027-01-08", "Göteborg"), ("2027-01-09", "Mölndal"), ("2027-01-10", "Borås"), ("2027-01-10", "Veddige"),
                  ("2027-01-11", "Varberg")]
        found = self.fetch_towns(pages, towns)
        self.assertEqual([(e["date"], e["city"]) for e in found], events)
        self.assertEqual(found[-1]["venue"], "V, Småby")

        # The second page of Gothenburg fails, so its first one isn't enough either.
        del pages[goteborg + "?page=2"]
        with self.assertRaises(PartlyFailed) as failure:
            self.fetch_towns(pages, towns)
        self.assertEqual([(e["date"], e["city"]) for e in failure.exception.events], events[2:])
        self.assertEqual(failure.exception.towns, ["Göteborg"])

        for few in ({}, {varberg: pages[varberg]}):  # three failures are taken as all of them
            with self.assertRaises(RuntimeError):
                self.fetch_towns(few, ["Göteborg", "Borås", "Halmstad", "Varberg"])

    def test_build_keeps_the_gigs_of_failed_towns(self):
        def gig(name, city, **more):
            return {**event([name], title=name, city=city), "date": "9999-01-01", **more}
        previous = [gig(n, c, source=s, metal="yes") for n, c, s in (
            ("Old", "Göteborg", "spelning.se"), ("Old nearby", "Mölndal", "spelning.se"), ("Gone", "Borås", "spelning.se"),
            ("Gone too", "Kungälv", "spelning.se"), ("Other site", "Göteborg", "Elsewhere"))]
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            (root / "site").mkdir()
            with (mock.patch.object(build, "ROOT", root), mock.patch("builtins.print"),
                  mock.patch.object(build, "get_json", return_value={"events": previous}),
                  mock.patch.object(build, "load_sites", return_value={"spelning": spelning}),
                  mock.patch.object(build, "classify", return_value="yes"),
                  mock.patch.object(build, "fetch_site", side_effect=PartlyFailed(
                      [gig("New", "Borås")], {"Göteborg": OSError("timed out")}))):
                build.main()
            output = json.loads((root / "site" / "events.json").read_text("utf-8"))
        self.assertEqual({e["title"] for e in output["events"]}, {"New", "Old", "Old nearby"})
        self.assertEqual(output["sources"], {"spelning.se": "ok (1), Göteborg failed, kept 2"})

    def test_save_replaces_the_whole_fixture(self):
        row = ('<a class="event-open" href="https://x/a"><time datetime="2027-01-01"></time><h3>A</h3></a>')
        with tempfile.TemporaryDirectory() as folder:
            page, expected = (pathlib.Path(folder) / f"the_abyss.{x}" for x in ("html", "json"))
            for html, has_events in ((row, True), ("new layout", False)):
                with (mock.patch.object(check, "FIXTURES", pathlib.Path(folder)), mock.patch("builtins.print"),
                      mock.patch.object(check, "download", return_value=html),
                      mock.patch("sys.argv", ["check", "the_abyss", "--save"])):
                    check.main()
                self.assertIn(html, page.read_text("utf-8"))
                self.assertEqual(expected.exists(), has_events)

    def test_split_artists(self):
        for title, artists in {
            "A + B | C x D": ["A", "B", "C", "D"],
            "A + Support Spring!+ B": ["A", "Spring!", "B"],
            "A (UK) + support: B (solo)": ["A", "B"],
            "A feat. B - SLUTSÅLT": ["A", "B"],
            "City Saints + support (Fred)": ["City Saints"],
            "Axel & Max": ["Axel & Max"],
            "A – The Big Tour": ["A"],
            'Tim "Ripper" Owens @ Klubb HADES': ['Tim "Ripper" Owens'],
            "A + Riket@klubb dissonans": ["A", "Riket"],
            "A (UK) @ Venue + B 4/2 @ Venue": ["A", "B"],
            "A (UK) 4/2": ["A"],
            "Viking - A Live Action Musical": ["Viking - A Live Action Musical"],
            "The Abyss Festival (19–20 feb)": ["The Abyss Festival"],
            "": [""],
        }.items():
            with self.subTest(title=title):
                self.assertEqual(split_artists(title), artists)

        self.assertEqual(split_bill("A, B (US) & C 4/2"), ["A", "B", "C"])
        self.assertEqual(split_bill("Prince Daddy & the Hyena + D"), ["Prince Daddy & the Hyena", "D"])
        self.assertEqual(split_bill("Black & White Party med A & B"), ["A", "B"])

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
        own = [event(["Stratovarious", "X"], venue="Monument 031"), event(["Y"], venue="Pustervik")]
        merged = dedupe(own, [
            event(["Stratovarius"], text="metal", venue="Monument"),  # misspelt by the venue
            event(["The Y"], venue="Moved"),
            event(["Someone else"], venue="Monument"),  # the venue knows better
            event(["Z"], venue="Elsewhere"),
            event(["Q"], venue="Elsewhere"),
        ])
        self.assertEqual([e["artists"] for e in merged], [["Stratovarious", "X"], ["Y"], ["Z"], ["Q"]])
        self.assertIn("metal", merged[0]["text"])
        self.assertEqual(own[0]["text"], "")

    def test_dedupe_by_town(self):
        own = [event(["A"]), event(["B"], venue="Folkets Park")]
        merged = dedupe(own, [
            event(["A"], city="Mölndal"),  # the same gig
            event(["A"], city="Borås"),
            event(["C"], venue="Folkets Park", city="Huskvarna"),
        ])
        self.assertEqual([(e["artists"], e["city"]) for e in merged],
                         [(["A"], "Göteborg"), (["B"], "Göteborg"), (["A"], "Borås"), (["C"], "Huskvarna")])

    def test_distance(self):
        self.assertEqual(distance("Göteborg"), 0)
        self.assertAlmostEqual(distance("Borås"), 58, delta=2)
        self.assertAlmostEqual(distance("Halmstad"), 127, delta=2)
        self.assertIsNone(distance("Stockholm"))
        self.assertTrue(close("Ullared", "Falkenberg"))  # on both towns' pages at spelning.se
        self.assertFalse(close("Göteborg", "Borås"))
        self.assertTrue(close("Göteborg", "Stockholm"))  # not known to be far apart
        for town in TOWNS:
            self.assertLessEqual(distance(town), 150, town)

    def test_added(self):
        previous = [{**event(["The A", "B"]), "added": "2026-12-20"}, event(["C"]),
                    {**event(["D"]), "date": "2027-01-02", "added": "2026-12-20"}]
        events = [event(["A"]), event(["C"]), event(["D"])]  # D is on another day now
        set_added(events, previous, "2026-12-27")
        self.assertEqual([e["added"] for e in events], ["2026-12-20", "", "2026-12-27"])
        set_added(events, [], "2026-12-27")
        self.assertEqual([e["added"] for e in events], ["2026-12-27"] * 3)

    def test_build_with_empty_previous_list(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            (root / "site").mkdir()
            gig = {**event(["A"], title="A"), "date": "9999-01-01"}
            with (mock.patch.object(build, "ROOT", root),
                  mock.patch.object(build, "get_json", return_value={"events": []}),
                  mock.patch.object(build, "load_sites", return_value={"test": the_abyss}),
                  mock.patch.object(build, "fetch_site", return_value=[gig]),
                  mock.patch.object(build, "classify", return_value="yes"),
                  mock.patch("builtins.print")):
                build.main()
            output = json.loads((root / "site" / "events.json").read_text("utf-8"))
            self.assertEqual(output["events"][0]["added"], output["updated"][:10])
            self.assertEqual(output["events"][0]["km"], 0)

    def test_build_without_previous_list_does_not_publish(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            (root / "site").mkdir()
            output = root / "site" / "events.json"
            output.write_text("existing output", "utf-8")
            for result, error in ((OSError("fetch failed"), OSError), ({"events": None}, ValueError)):
                with (self.subTest(result=result), mock.patch.object(build, "ROOT", root),
                      mock.patch.object(build, "get_json", side_effect=result if isinstance(result, Exception) else None,
                                        return_value=result),
                      mock.patch.object(build, "load_sites") as sites):
                    with self.assertRaises(error):
                        build.main()
                    sites.assert_not_called()
                    self.assertEqual(output.read_text("utf-8"), "existing output")


if __name__ == "__main__":
    unittest.main()
