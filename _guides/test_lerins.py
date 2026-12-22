"""Bilingual island choices share the standard independent source expiry rules."""
from datetime import date
from unittest import TestCase
from xml.etree import ElementTree

from build import ORIGIN, SITE, site_manifest
from travel_guides import RELATED, select


class LerinsChoices(TestCase):
    def setUp(self):
        manifest = site_manifest()
        self.raw = manifest["travel_guides"]
        self.scope = manifest["travel_release"]

    def render(self, day):
        guides, _ = select(self.raw, self.scope, date.fromisoformat(day), pages_source=False)
        return next(copy for family, copy in guides if family["id"] == "lerins")

    def test_ticket_windows_and_independent_withdrawal(self):
        first = self.render("2026-12-22")
        last = self.render("2027-01-12")
        stale = self.render("2027-01-13")
        self.raw["sources"]["honorat-ferry"]["expires_on"] = "2026-12-22"
        partial = self.render("2026-12-23")
        for lang, html in first.items():
            self.assertEqual(html, last[lang])
            self.assertEqual(html.count('scope="row"'), 2)
            self.assertEqual(html.count('<time datetime="2027-01-12">'), 6)
            for source in ("marguerite-ferry", "honorat-ferry", "golfe-ferry", "cannes-rail",
                           "lerins-return", "cannes-ferries"):
                link = f'href="{self.raw["sources"][source]["url"]}"'
                self.assertIn(link, html)
                self.assertIn(link, stale[lang])
            for token in ("same-day return", "reserve a return time", "winter closure") if lang == "en" else (
                    "dans la journée", "réserver l’horaire", "fermeture hivernale"):
                self.assertIn(token, html)
                self.assertNotIn(token, stale[lang])
            self.assertNotIn("<time ", stale[lang])
            self.assertEqual(partial[lang].count("<time "), 5)
            self.assertNotIn("reserve a return time" if lang == "en" else "réserver l’horaire", partial[lang])

    def test_release_owners_and_links(self):
        routes = self.scope["routes"]
        locations = [item.text for item in ElementTree.parse(SITE / "sitemap.xml").findall(".//{*}loc")]
        self.assertEqual(len(locations), len(set(locations)))
        for lang, path in routes["lerins"].items():
            html = (SITE / path[1:]).read_text()
            self.assertEqual(locations.count(ORIGIN + path), 1)
            self.assertEqual(html.count('rel="canonical"'), 1)
            self.assertIn(f'rel="canonical" href="{ORIGIN}{path}"', html)
            for code, alternate in routes["lerins"].items():
                self.assertIn(f'hreflang="{code}" href="{ORIGIN}{alternate}"', html)
            for owner in (routes["cannes-suquet-vieux-port"][lang], RELATED["rail"][lang][0]):
                self.assertEqual(html.count(f'href="{owner}"'), 1)
                self.assertEqual((SITE / owner[1:]).read_text().count(f'href="{path}"'), 1)
