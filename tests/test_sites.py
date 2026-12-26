"""Every site is parsed from a saved page and compared with the expected events."""
import datetime, json, pathlib, re, unittest
from unittest import mock

from gigs.sites import load_sites, validate

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


class SiteTests(unittest.TestCase):
    def test_interface(self):
        sites = load_sites()
        for key, site in sites.items():
            with self.subTest(site=key):
                self.assertTrue(site.NAME)
                self.assertTrue(hasattr(site, "fetch") or (site.URL and hasattr(site, "parse")))
        self.assertEqual(len({s.NAME for s in sites.values()}), len(sites))

    def test_no_orphan_fixtures(self):
        self.assertLessEqual({p.stem for p in FIXTURES.glob("*.*")}, set(load_sites()))


def _fixture_test(key, site):
    def test(self):
        page, expected = FIXTURES / f"{key}.html", FIXTURES / f"{key}.json"
        if not page.exists() or not expected.exists():
            self.skipTest(f"no complete fixture, run: python -m gigs.check {key} --save")
        html = page.read_text("utf-8")
        saved = datetime.date.fromisoformat(re.match(r"<!-- saved (\S+) -->", html)[1])
        with mock.patch("gigs.dates.today", return_value=saved):
            events = validate(list(site.parse(html)))
        self.assertTrue(events)
        self.assertEqual(events, json.loads(expected.read_text("utf-8")))
    return test


for _key, _site in load_sites().items():
    if hasattr(_site, "parse") and not hasattr(_site, "fetch"):
        setattr(SiteTests, f"test_{_key}", _fixture_test(_key, _site))
