from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import build
import seasonal_months


class SeasonalMonthTests(unittest.TestCase):
    def setUp(self):
        self.manifest = build.site_manifest()
        self.today = build.parse_date("2026-12-15")

    def test_exact_preview_and_unchanged_release(self):
        with TemporaryDirectory() as work:
            preview, release = (Path(work) / x for x in ("preview", "release"))
            snapshot = build.eligible_data(self.today)
            build.build(preview, self.manifest, snapshot, preview=True, month_candidate=True)
            build.build(release, self.manifest, snapshot, release_requested=True)
            about = (preview / "about.html").read_text()
            sitemap = (release / "sitemap.xml").read_text()
            routes = []
            for item in self.manifest["seasonal_months"]["months"]:
                for language, data in item["locales"].items():
                    route = data["route"]
                    routes.append(route)
                    page = (preview / route[1:]).read_text()
                    self.assertIn(f'<html lang="{language}">', page)
                    self.assertIn('content="noindex,follow"', page)
                    self.assertIn('data-enquiry-surface="guide"', page)
                    self.assertIn(item["source"], page)
                    self.assertIn("06088001", page)
                    self.assertIn("1991–2020", page)
                    self.assertIn(route, about)
                    self.assertNotIn(route, sitemap)
                    self.assertFalse((release / route[1:]).exists())
            self.assertEqual(len(set(routes)), 6)
            self.assertEqual(sitemap.count("<loc>"), 35)
            with self.assertRaisesRegex(ValueError, "preview-only"):
                build.build(Path(work) / "invalid", self.manifest, snapshot,
                            release_requested=True, month_candidate=True)

    def test_rejects_bad_baseline_and_duplicate_month(self):
        data = deepcopy(self.manifest["seasonal_months"])
        data["period"] = [1981, 2010]
        with self.assertRaisesRegex(ValueError, "provenance"):
            seasonal_months.select(data)
        data = deepcopy(self.manifest["seasonal_months"])
        data["months"].append(data["months"][0])
        with self.assertRaisesRegex(ValueError, "seasonal month"):
            seasonal_months.select(data)
