from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as XML
from unittest.mock import patch

from build_tools import ORIGIN, PATHS, SITE, build, site_manifest, strip_tools_block

AS_OF = date(2026, 12, 15)


def tree(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


class ToolsBuildTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_replays_and_preserves_sitemap_and_live_guides(self):
        first, second = self.root / "first", self.root / "second"
        build(first, AS_OF)
        build(second, AS_OF)
        self.assertEqual(tree(first), tree(second))
        self.assertEqual((first / "sitemap.xml").read_bytes(), strip_tools_block((SITE / "sitemap.xml").read_bytes()))
        for guide in (*SITE.glob("guides/*.html"), *SITE.glob("fr/guides/*.html")):
            self.assertEqual((first / guide.relative_to(SITE)).read_bytes(), guide.read_bytes())
        for locale, paths in PATHS.items():
            for path in paths.values():
                html = (first / path[1:]).read_text()
                self.assertIn(f'<html lang="{locale}">', html)
                self.assertIn('content="noindex,follow"', html)
                self.assertNotIn('rel="canonical"', html)
                self.assertNotIn("hreflang=", html)
                self.assertNotIn("<form", html)
                self.assertNotIn(path, (first / "sitemap.xml").read_text())
                for parent in ("index.html", "about.html"):
                    self.assertIn(f'href="{path}"', (first / parent).read_text())

    def test_release_has_only_four_indexable_tool_urls(self):
        target = self.root / "release"
        build(target, AS_OF, release=True)
        sitemap = (target / "sitemap.xml").read_bytes()
        original = [node.text for node in XML.fromstring(strip_tools_block(sitemap)).findall(".//{*}loc")]
        additions = [ORIGIN + route for paths in PATHS.values() for route in paths.values()]
        festive_routes = {ORIGIN + route for pair in site_manifest()["festive_release"]["routes"].values()
                          for route in pair.values()}
        self.assertEqual(len(set(original) - festive_routes), 11)
        self.assertTrue(festive_routes <= set(original))
        self.assertCountEqual([node.text for node in XML.fromstring(sitemap).findall(".//{*}loc")], original + additions)
        for locale, paths in PATHS.items():
            for kind, route in paths.items():
                html = (target / route[1:]).read_text()
                self.assertNotIn("noindex", html)
                self.assertIn(f'<html lang="{locale}">', html)
                self.assertIn(f'<link rel="canonical" href="{ORIGIN}{route}">', html)
                for alternate, alternate_paths in PATHS.items():
                    self.assertIn(f'hreflang="{alternate}" href="{ORIGIN}{alternate_paths[kind]}"', html)
        for path, data in tree(target).items():
            self.assertEqual(data, (SITE / path).read_bytes(), path)

    def test_stale_starters_block_indexable_release(self):
        with self.assertRaisesRegex(ValueError, "Refresh starter"):
            build(self.root / "stale-release", date(2027, 4, 15), release=True)

    def test_one_evidence_edit_updates_both_tool_languages(self):
        manifest = site_manifest()
        family = next(family for family in manifest["families"] if family["id"] == "antibes-car-free")
        record = next(record for record in family["records"] if record["id"] == "old-town-gravette")
        for locale, marker in (("en", "Evidence check"), ("fr", "Vérification des sources")):
            record["locales"][locale]["on_arrival"] += f" {marker}."
        with patch("build_tools.site_manifest", return_value=manifest):
            build(self.root / "updated", AS_OF)
        for locale, marker in (("en", "Evidence check"), ("fr", "Vérification des sources")):
            plan = self.root / "updated" / PATHS[locale]["plan"][1:]
            self.assertIn(marker, plan.read_text())

    def test_expired_input_disables_itinerary_and_preserves_budget_and_guides(self):
        target = self.root / "expired"
        build(target, date(2027, 4, 15))
        for locale, paths in PATHS.items():
            plan = (target / paths["plan"][1:]).read_text()
            self.assertNotIn("old-town-gravette", plan)
            self.assertNotIn('id="controls"', plan)
            self.assertIn('role="status"', plan)
            self.assertIn('href="/' + ("fr/" if locale == "fr" else "") + 'guides/', plan)
            budget = (target / paths["budget"][1:]).read_text()
            self.assertIn('id="lodging"', budget)
            self.assertNotIn('value="0"', budget)
