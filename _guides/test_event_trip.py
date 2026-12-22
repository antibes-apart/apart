from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from annual_events import select
from build import build, eligible_data, site_manifest
from verify_event_trip_export import PATHS


class EventTripTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()

    def test_exact_dated_decisions_do_not_extend_unverified_dates(self):
        with TemporaryDirectory() as tmp:
            for day, live in ((date(2026, 12, 22), True), (date(2027, 1, 13), False)):
                target = Path(tmp) / str(day)
                report = build(target, self.manifest, eligible_data(day), release_requested=True, render_pages=True)
                self.assertFalse(report["jazz-a-juan"]["dates_current"])
                self.assertEqual(report["monte-carlo-masters"]["dates_current"], live)
                for key in ("jazz-a-juan", "monte-carlo-masters"):
                    self.assertTrue(all(x is live for x in report[key]["decision_current"].values()))
                for path in PATHS:
                    html = (target / path).read_text()
                    lang = "fr" if path.startswith("fr/") else "en"
                    self.assertEqual(html.count('class="annual-visitor-decisions"'), 1)
                    self.assertIn('rel="canonical"', html)
                    self.assertIn('hreflang="en"', html)
                    self.assertIn('hreflang="fr"', html)
                    self.assertIn("#enquiry", html)
                    if "jazz" in path:
                        self.assertIn("jazzajuan.com/programmation-2027/", html)
                        self.assertIn("les-parcs-et-jardins/la-pinede", html)
                        self.assertNotRegex(html, r'datetime="2027-07-')
                        marker = "does not establish a complete dated edition" if lang == "en" else "ne permet pas de confirmer les dates complètes"
                        self.assertEqual(marker in html, live)
                    else:
                        self.assertIn("montecarlotennismasters.com/en/tournament/tournament-info/", html)
                        self.assertIn("montecarlotennismasters.com/en/practical-information/travel-options/", html)
                        self.assertEqual('datetime="2027-04-03"' in html, live)
                        marker = "available only in the official tournament ticket app" if lang == "en" else "disponibles uniquement dans l’application officielle"
                        self.assertEqual(marker in html, live)
                        marker = "not accessible to people with reduced mobility" if lang == "en" else "n’est pas accessible aux personnes à mobilité réduite"
                        self.assertEqual(marker in html, live)

    def test_decision_source_and_expiry_fail_closed(self):
        raw = deepcopy(self.manifest["annual_events"])
        event = next(e for e in raw["events"] if e["id"] == "monte-carlo-masters")
        event["decision_support"][0]["url"] = "https://example.com/tickets"
        with self.assertRaisesRegex(ValueError, "decision source"):
            select(raw, date(2026, 12, 22))
        raw = deepcopy(self.manifest["annual_events"])
        event = next(e for e in raw["events"] if e["id"] == "jazz-a-juan")
        event["decision_support"][0]["review_until"] = "2027-12-22"
        with self.assertRaisesRegex(ValueError, "decision review window"):
            select(raw, date(2026, 12, 22))
