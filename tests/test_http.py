import http.client, io, unittest, urllib.error
from unittest import mock

from gigs import http as gigs_http

URL = "https://example.com/calendar/"


def status(code):
    return urllib.error.HTTPError("https://example.com/robots.txt", code, "reason", {}, io.BytesIO())


class RobotsTests(unittest.TestCase):
    def setUp(self):
        gigs_http._robots.cache_clear()
        self.addCleanup(gigs_http._robots.cache_clear)

    def ask(self, *answers):
        """The error for URL, or None if allowed, and the number of requests and pauses made."""
        with (mock.patch("gigs.http.get_text", side_effect=answers) as get,
              mock.patch("gigs.http.time.sleep") as sleep, mock.patch("builtins.print")):
            error = None
            try:
                gigs_http.require_allowed(URL)
            except RuntimeError as e:
                error = str(e)
            return error, get.call_count, sleep.call_count

    def test_rules(self):
        self.assertEqual(self.ask("User-agent: *\nDisallow: /wp-admin/"), (None, 1, 0))

    def test_forbidden(self):
        self.assertEqual(self.ask("User-agent: *\nDisallow: /"),
                         (f"robots.txt does not allow {URL}", 1, 0))

    def test_missing_file_allows(self):
        self.assertEqual(self.ask(status(404)), (None, 1, 0))

    def test_passing_failure_is_tried_again(self):
        for failure in (TimeoutError("timed out"), urllib.error.URLError("no route"), status(503),
                        http.client.IncompleteRead(b"")):
            with self.subTest(failure=failure):
                gigs_http._robots.cache_clear()
                self.assertEqual(self.ask(failure, "User-agent: *\nDisallow:"), (None, 2, 1))

    def test_rules_after_a_failure_are_honoured(self):
        self.assertEqual(self.ask(status(503), "User-agent: *\nDisallow: /"),
                         (f"robots.txt does not allow {URL}", 2, 1))

    def test_lasting_failure_refuses_with_the_reason(self):
        error, requests, pauses = self.ask(*[TimeoutError("timed out")] * 3)
        self.assertEqual(error, f"robots.txt could not be read for {URL}: TimeoutError('timed out')")
        self.assertEqual((requests, pauses), (3, 2))
        self.assertEqual(self.ask(), (error, 0, 0))  # remembered for the rest of the run

    def test_refusal_is_not_tried_again(self):
        for code in (401, 403, 429):
            with self.subTest(code=code):
                gigs_http._robots.cache_clear()
                error, requests, _ = self.ask(status(code))
                self.assertIn(str(code), error)
                self.assertEqual(requests, 1)


if __name__ == "__main__":
    unittest.main()
