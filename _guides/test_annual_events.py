from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as XML

import build
import annual_events


def dt(text):
    return build.parse_date(text)


def urls(root):
    return {n.text for n in XML.parse(root / "sitemap.xml").findall(".//{*}loc")}


class AnnualEventTests(unittest.TestCase):
    def setUp(self):
        self.manifest = build.site_manifest()
        self.manifest.pop("annual_comparisons")  # isolate the original K/L scope
        self.manifest.pop("seasonal_stays")  # isolate the historic edition lane

    def test_scoped_release_and_stable_fallback(self):
        approved = self.manifest["annual_release"]
        routes = {route for pair in approved["routes"].values() for route in pair.values()}
        self.assertEqual(len(routes), 14)
        with TemporaryDirectory() as work:
            root = Path(work)
            data = build.eligible_data(dt("2026-12-15"))
            old = {k: v for k, v in self.manifest.items() if k != "annual_release"}
            build.build(root / "old", old, data, release_requested=True, render_pages=True)
            build.build(root / "fresh", self.manifest, data, release_requested=True, render_pages=True)
            build.build(root / "stale", self.manifest, build.eligible_data(dt("2027-01-13")),
                        release_requested=True, render_pages=True)
            build.build(root / "preview", self.manifest, data, preview=True, annual_candidate=True)
            self.assertEqual(len(urls(root / "fresh")), len(urls(root / "old")) + len(routes))
            self.assertEqual(urls(root / "fresh"), urls(root / "stale"))
            self.assertEqual(urls(root / "fresh") - urls(root / "old"), {build.ORIGIN + p for p in routes})
            for p in (root / "old").rglob("*"):
                if p.is_file() and p.name not in {"about.html", "sitemap.xml"}:
                    self.assertEqual(p.read_bytes(), (root / "fresh" / p.relative_to(root / "old")).read_bytes())
            for key, pair in approved["routes"].items():
                has_dates = key in {"voiles-antibes", "monte-carlo-masters", "monaco-grand-prix", "nice-cannes-marathon"}
                for locale, path in pair.items():
                    fresh = (root / "fresh" / path[1:]).read_text()
                    stale = (root / "stale" / path[1:]).read_text()
                    preview = (root / "preview" / path[1:]).read_text()
                    self.assertEqual("<time" in fresh, has_dates)
                    self.assertNotIn("<time", stale)
                    specific = next(e["locales"][locale]["planning"] for e in self.manifest["annual_events"]["events"] if e["id"] == key)
                    from html import escape
                    self.assertIn(escape(specific), fresh)
                    self.assertNotIn(escape(specific), stale)
                    self.assertIn(f'rel="canonical" href="{build.ORIGIN}{path}"', stale)
                    self.assertIn('content="noindex,follow"', preview)
                    self.assertIn('data-enquiry-surface="guide"', stale)
                    for other, alt in pair.items():
                        self.assertIn(f'hreflang="{other}" href="{build.ORIGIN}{alt}"', stale)

    def test_independent_expiry_and_exact_release_pin(self):
        raw = deepcopy(self.manifest["annual_events"])
        e = next(e for e in raw["events"] if e["id"] == "voiles-antibes")
        e["access_review_until"] = "2026-12-18"
        _, report = annual_events.select(raw, dt("2026-12-19"))
        self.assertTrue(report[e["id"]]["dates_current"])
        self.assertFalse(report[e["id"]]["access_current"])
        pin = deepcopy(self.manifest["annual_release"])
        pin["routes"][e["id"]]["fr"] = "/wrong.html"
        with self.assertRaisesRegex(ValueError, "exact cohort"):
            annual_events.select(raw, dt("2026-12-19"), approval=pin)
