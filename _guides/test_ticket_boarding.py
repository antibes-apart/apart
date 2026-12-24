"""Passenger-specific ticket and validation claims on the existing transport owner."""
from datetime import date
import unittest
from source_review_queue import report

SOURCES = {"ticket-choice-sudazur-family", "ticket-choice-zou-single",
           "ticket-choice-envibus-family", "ticket-choice-envibus-validation"}
PAGES = {"en": "/guides/french-riviera-transport-pass.html",
         "fr": "/fr/guides/pass-transports-cote-azur.html"}

class TicketBoardingTests(unittest.TestCase):
    def test_exact_owner_and_review_boundaries(self):
        for day,state in [(date(2026,12,23),"future"), (date(2026,12,24),"current"),
                          (date(2027,1,12),"current"), (date(2027,1,13),"stale")]:
            with self.subTest(day=day):
                rows=[r for r in report(day,7)["rows"] if r["source_id"] in SOURCES]
                self.assertEqual(len(rows),4)
                self.assertEqual({r["source_id"] for r in rows}, SOURCES)
                self.assertTrue(all(r["owner"]=="riviera-transport-pass" and r["routes"]==PAGES
                                    and r["state"]==state and r["fallback_kind"]=="fallback"
                                    and r["effective_expires_on"]=="2027-01-12" for r in rows))
