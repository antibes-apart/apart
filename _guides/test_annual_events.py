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
        self.assertEqual(len(routes), 16)
        with TemporaryDirectory() as work:
            root = Path(work)
            data = build.eligible_data(dt("2026-12-22"))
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
                    old_text=p.read_bytes()
                    new_text=(root / "fresh" / p.relative_to(root / "old")).read_bytes()
                    from html import escape
                    m=next(e for e in self.manifest["annual_events"]["events"] if e["id"]=="riviera-museum-weekend")
                    for owner, labels in m["links_from"].items():
                        source=self.manifest["travel_guides"]["guides"][owner]
                        for lang, page in source["locales"].items():
                            if p.relative_to(root / "old").as_posix() != page["route"][1:]:
                                continue
                            target=m["locales"][lang]["route"]
                            block=f'<p class="trip-option"><a href="{target}">{escape(labels[lang])}</a></p>'.encode()
                            self.assertEqual(new_text.count(block),1)
                            new_text=new_text.replace(block,b"")
                    self.assertEqual(old_text,new_text)
            for key, pair in approved["routes"].items():
                has_dates = key in {"voiles-antibes", "monte-carlo-masters", "monaco-grand-prix", "nice-cannes-marathon", "riviera-museum-weekend"}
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
