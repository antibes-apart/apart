from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import build
import local_places


class LocalPlaceTests(unittest.TestCase):
    def setUp(self):
        self.manifest = build.site_manifest()
        self.today = build.parse_date("2026-12-15")

    def test_exact_preview_and_unchanged_release(self):
        with TemporaryDirectory() as work:
            preview, release = (Path(work) / x for x in ("preview", "release"))
            snapshot = build.eligible_data(self.today)
            build.build(preview, self.manifest, snapshot, preview=True, place_candidate=True)
            build.build(release, self.manifest, snapshot, release_requested=True)
            about = (preview / "about.html").read_text()
            sitemap = (release / "sitemap.xml").read_text()
            routes = []
            for item in self.manifest["local_places"]["places"]:
                for language, data in item["locales"].items():
                    route = data["route"]
                    routes.append(route)
                    page = (preview / route[1:]).read_text()
                    self.assertIn(f'<html lang="{language}">', page)
                    self.assertIn('content="noindex,follow"', page)
                    self.assertIn('data-enquiry-surface="guide"', page)
                    self.assertIn(item["source"], page)
                    self.assertIn("/outils/itineraire.html" if language == "fr" else "/tools/itinerary.html", page)
                    self.assertIn(route, about)
                    self.assertNotIn(route, sitemap)
                    self.assertFalse((release / route[1:]).exists())
            self.assertEqual(len(set(routes)), 6)
            self.assertEqual(sitemap.count("<loc>"), 35)
            with self.assertRaisesRegex(ValueError, "preview-only"):
                build.build(Path(work) / "invalid", self.manifest, snapshot,
                            release_requested=True, place_candidate=True)

    def test_monday_opening_exception_and_stale_partial_closure(self):
        data = deepcopy(self.manifest["local_places"])
        _, fresh = local_places.select(data, build.parse_date("2026-12-21"))
        self.assertTrue(fresh["picasso-museum-antibes"]["weekly_closure_shown"])
        self.assertTrue(fresh["fort-carre-antibes"]["weekly_closure_shown"])
        self.assertTrue(fresh["cap-antibes-coastal-path"]["partial_closure_claim_shown"])
        pairs, stale = local_places.select(data, build.parse_date("2027-01-13"))
        self.assertFalse(any(f["weekly_closure_shown"] or f["partial_closure_claim_shown"] for f in stale.values()))
        self.assertFalse(any("<time" in copy["en"] for _, copy in pairs))
        data["places"][0]["source"] = "https://example.com/"
        with self.assertRaisesRegex(ValueError, "Unofficial|unofficial"):
            local_places.select(data, self.today)
