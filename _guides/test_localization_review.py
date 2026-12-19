from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import parse_date, site_manifest
from localization_review import generate, typed_gate

DAY = parse_date("2026-12-19")


class LocalizationTests(unittest.TestCase):
    def test_preview_exports_only_reviewed_languages(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "review"
            generate(root, "fr", DAY)
            self.assertFalse((root / "sitemap.xml").exists())
            self.assertIn("Disallow: /", (root / "robots.txt").read_text())
            for path in root.rglob("*.html"):
                markup = path.read_text()
                self.assertIn("noindex", markup)
                self.assertNotIn('rel="canonical"', markup)
                self.assertNotRegex(markup, r"<link[^>]*hreflang=")

    def test_unsupported_locale_has_no_fallback(self):
        with self.assertRaisesRegex(ValueError, "Unsupported review locale"):
            typed_gate(site_manifest(), "de", DAY)

    def test_missing_translation_fails_closed(self):
        manifest = site_manifest()
        family = next(f for f in manifest["families"] if f["id"] == "nice-airport-antibes-train")
        family["records"][0]["locales"].pop("fr")
        with self.assertRaisesRegex(ValueError, "both languages"):
            typed_gate(manifest, "en", DAY)

    def test_missing_source_fails_closed(self):
        manifest = site_manifest()
        family = next(f for f in manifest["families"] if f["id"] == "nice-airport-antibes-train")
        manifest["route_sources"].pop(family["records"][0]["sources"][0])
        with self.assertRaisesRegex(ValueError, "missing or invalid route evidence"):
            typed_gate(manifest, "fr", DAY)

    def test_expired_evidence_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "Missing current route evidence"):
            typed_gate(site_manifest(), "fr", parse_date("2028-01-01"))
