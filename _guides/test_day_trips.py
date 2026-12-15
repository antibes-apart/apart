from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import build
import day_trips


class DayTripTests(unittest.TestCase):
    def setUp(self):
        self.manifest = build.site_manifest()
        self.today = build.parse_date("2026-12-15")

    def test_exact_preview_and_unchanged_release(self):
        with TemporaryDirectory() as work:
            preview, release = (Path(work) / x for x in ("preview", "release"))
            snapshot = build.eligible_data(self.today)
            build.build(preview, self.manifest, snapshot, preview=True, trip_candidate=True)
            build.build(release, self.manifest, snapshot, release_requested=True)
            about = (preview / "about.html").read_text()
            sitemap = (release / "sitemap.xml").read_text()
            routes = []
            for item in self.manifest["day_trips"]["trips"]:
                for language, data in item["locales"].items():
                    route = data["route"]
                    routes.append(route)
                    page = (preview / route[1:]).read_text()
                    self.assertIn(f'<html lang="{language}">', page)
                    self.assertIn('content="noindex,follow"', page)
                    self.assertIn('data-enquiry-surface="guide"', page)
                    self.assertIn(item["visit"], page)
                    self.assertIn(item["add"], page)
                    for leg in item["legs"]:
                        self.assertIn(leg[1], page)
                    self.assertIn(route, about)
                    self.assertNotIn(route, sitemap)
                    self.assertFalse((release / route[1:]).exists())
            self.assertEqual(len(set(routes)), 6)
            self.assertEqual(sitemap.count("<loc>"), 35)
            with self.assertRaisesRegex(ValueError, "preview-only"):
                build.build(Path(work) / "invalid", self.manifest, snapshot,
                            release_requested=True, trip_candidate=True)

    def test_stale_transfer_and_untrusted_access(self):
        data = deepcopy(self.manifest["day_trips"])
        pairs, statuses = day_trips.select(data, build.parse_date("2027-01-13"))
        self.assertTrue(all(not r["route_evidence_current"] for r in statuses.values()))
        self.assertFalse(any("Line 10" in copy["en"] for _, copy in pairs))
        data["trips"][0]["legs"][0][1] = "https://example.com/"
        with self.assertRaisesRegex(ValueError, "Unofficial"):
            day_trips.select(data, self.today)
