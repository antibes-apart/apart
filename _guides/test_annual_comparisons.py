from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import ORIGIN, build, eligible_data, site_manifest
from annual_comparisons import choose, inclusive_overlap
from annual_events import select
from verify_travel_export import sitemap, split_about


DAY = date(2026, 12, 19)
KEY = "voiles-antibes-compare-monaco-grand-prix"


class AnnualComparisonTest(unittest.TestCase):
    def setUp(self):
        self.m = site_manifest()
        self.c = self.m["annual_comparisons"]
        self.a = self.m["annual_events"]
        self.selected, _ = select(self.a, DAY, approval=self.m["annual_release"])

    def test_calendar_has_inclusive_edges_and_supports_distinct_windows(self):
        a,b,c = (date(2027,6,d) for d in (1,2,3))
        self.assertEqual(inclusive_overlap((a,b),(b,c)),(b,b))
        self.assertIsNone(inclusive_overlap((a,a),(b,c)))
        seasonal = deepcopy(self.c)
        annual = deepcopy(self.a)
        seasonal["comparisons"][0]["relation"] = "separate"
        seasonal["comparisons"][0]["events"][0]["window"] = ["2027-05-01", "2027-05-02"]
        next(e for e in annual["events"] if e["id"]=="voiles-antibes")["dates"] = ["2027-05-01", "2027-05-02"]
        _, report = choose(seasonal, annual, self.selected, DAY)
        self.assertEqual(report[KEY]["between_days"], 31)

    def test_current_evidence_expires_without_changing_public_markup(self):
        fresh, report = choose(self.c, self.a, self.selected, DAY)
        self.assertEqual(report[KEY]["overlap"], ["2027-06-03","2027-06-06"])
        for as_of in (date(2026,12,18), date(2027,1,13), date(2027,6,7)):
            stale, report = choose(self.c, self.a, self.selected, as_of)
            self.assertEqual(fresh, stale)
            self.assertFalse(report[KEY]["evidence_current"])
            self.assertIsNone(report[KEY]["overlap"])
        shifted = deepcopy(self.a)
        next(e for e in shifted["events"] if e["id"]=="voiles-antibes")["dates"] = ["2027-06-03","2027-06-06"]
        changed, report = choose(self.c, shifted, self.selected, DAY)
        self.assertEqual(fresh, changed)
        self.assertFalse(report[KEY]["evidence_current"])

    def test_unofficial_source_and_missing_anchor_fail_closed(self):
        staged, _ = choose(self.c, self.a, [], DAY)
        self.assertEqual(staged, [])
        bad = deepcopy(self.c)
        bad["comparisons"][0]["events"][0]["official"] = "https://www.voilesdantibes.com.example.net/"
        with self.assertRaises(ValueError):
            choose(bad, self.a, self.selected, DAY)

    def test_sitemap_fresh_stale_and_noindex_journeys(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            fresh, stale, preview = (root / s for s in ("fresh","stale","preview"))
            build(fresh, self.m, eligible_data(DAY), release_requested=True, render_pages=True)
            build(stale, self.m, eligible_data(date(2027,1,13)), release_requested=True, render_pages=True)
            build(preview, {**self.m,"travel_preview": True}, eligible_data(DAY), preview=True, annual_candidate=True)
            compare = self.c["comparisons"][0]
            paths = [p["route"] for p in compare["locales"].values()]
            public = sitemap((fresh/"sitemap.xml").read_bytes())
            assert all(ORIGIN+p in public for p in paths)
            _,_,links = split_about((fresh/"about.html").read_bytes())
            for lang,p in compare["locales"].items():
                url = p["route"]
                html = (fresh/url[1:]).read_text()
                self.assertEqual(html, (stale/url[1:]).read_text())
                self.assertIn(f'<html lang="{lang}">',html)
                self.assertIn(f'rel="canonical" href="{ORIGIN}{url}"',html)
                self.assertNotRegex(html, "2027|June [2-6]|[2-6] juin")
                self.assertEqual(html.count('<h3>'),2)
                self.assertEqual(links[url],1)
                for alt in compare["locales"].values():
                    self.assertIn(ORIGIN+alt["route"],html)
                noindex = (preview/url[1:]).read_text()
                self.assertIn("noindex,follow",noindex)
                self.assertNotIn('rel="canonical"',noindex)
                self.assertNotIn(ORIGIN+url,sitemap((preview/"sitemap.xml").read_bytes()))


if __name__ == "__main__":
    unittest.main()
