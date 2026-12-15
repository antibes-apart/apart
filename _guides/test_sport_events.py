from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import build
import sport_events


class LocalEventTests(unittest.TestCase):
    def setUp(self):
        self.manifest = build.site_manifest()
        self.today = build.parse_date("2026-12-15")

    def test_exact_preview_and_unchanged_release(self):
        with TemporaryDirectory() as work:
            preview, release = (Path(work) / x for x in ("preview", "release"))
            snapshot = build.eligible_data(self.today)
            build.build(preview, self.manifest, snapshot, preview=True, sport_candidate=True)
            build.build(release, self.manifest, snapshot, release_requested=True)
            about = (preview / "about.html").read_text()
            sitemap = (release / "sitemap.xml").read_text()
            routes = []
            for item in self.manifest["sport_events"]["events"]:
                for language, data in item["locales"].items():
                    route = data["route"]
                    routes.append(route)
                    page = (preview / route[1:]).read_text()
                    self.assertIn(f'<html lang="{language}">', page)
                    self.assertIn('content="noindex,follow"', page)
                    self.assertIn('data-enquiry-surface="guide"', page)
                    self.assertIn(item["official"], page)
                    self.assertIn(route, about)
                    self.assertNotIn(route, sitemap)
                    self.assertFalse((release / route[1:]).exists())
            self.assertEqual(len(set(routes)), 6)
            self.assertEqual(sitemap.count("<loc>"), 35)
            with self.assertRaisesRegex(ValueError, "preview-only"):
                build.build(Path(work) / "invalid", self.manifest, snapshot,
                            release_requested=True, sport_candidate=True)

    def test_correction_scoped_to_one_pair_and_expiry_withdraws_dates(self):
        data = self.manifest["sport_events"]
        pairs, statuses = sport_events.select(data, self.today)
        self.assertIn("race bib", next(f for f, _ in pairs if f["id"] == "nice-cannes-marathon")["locales"]["en"]["planning"])
        self.assertEqual(statuses["monte-carlo-masters"]["edition_state"], "confirmed")
        changed = deepcopy(data)
        next(e for e in changed["events"] if e["id"] == "monte-carlo-masters")["dates"] = None
        corrected, _ = sport_events.select(changed, self.today)
        self.assertEqual([a[0]["id"] for a, b in zip(pairs, corrected) if a != b], ["monte-carlo-masters"])
        expired, _ = sport_events.select(data, build.parse_date("2027-01-13"))
        self.assertEqual([f for f, _ in pairs], [f for f, _ in expired])
        self.assertFalse(any("<time" in html for _, pair in expired for html in pair.values()))

    def test_untrusted_event_host_rejected(self):
        data = deepcopy(self.manifest["sport_events"])
        data["events"][0]["official"] = "https://example.com/"
        with self.assertRaisesRegex(ValueError, "Unofficial"):
            sport_events.select(data, self.today)
