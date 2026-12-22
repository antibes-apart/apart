"""Existing owner, independent source expiry and reciprocal bilingual choices."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree

from build import ORIGIN, SITE, build, eligible_data, site_manifest
from travel_guides import RELATED

class CoastalAccess(TestCase):
    def setUp(self):
        self.m = site_manifest()
        self.routes = self.m["travel_release"]["routes"]["cap-antibes-coastal-path"]
        self.transport = self.m["transport_decisions"]["decision"]["locales"]

    def test_independent_expiry_and_no_reopening_claim(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for day in ("2026-12-22", "2027-01-01", "2027-01-06", "2027-01-13"):
                build(root / day, self.m, eligible_data(date.fromisoformat(day)),
                      release_requested=True, render_pages=True)
            for lang, coast in self.routes.items():
                reads = [(root / d / coast[1:]).read_text() for d in
                         ("2026-12-22", "2027-01-01", "2027-01-06", "2027-01-13")]
                phrases = ("19-space", "Chênes Verts", "31 May 2027") if lang == "en" else (
                           "19 places", "Chênes Verts", "31 mai 2027")
                for i, marker in enumerate(phrases):
                    for j, html in enumerate(reads):
                        self.assertEqual(marker in html, j <= i, (lang, marker, j))
                self.assertIn("A previous end date does not establish" if lang == "en" else
                              "La fin d’un ancien arrêté ne signifie pas", reads[-1])
                for html in reads:
                    self.assertIn('href="' + RELATED["transport"][lang][0] + '"', html)
                    self.assertEqual(html.count('<table class="travel-choices"'), 2)
                    self.assertIn("securisation-dune-partie-du-sentier-du-littoral-1", html)
                parking = self.transport[lang]["route"][1:]
                first = (root / "2026-12-22" / parking).read_text()
                stale = (root / "2027-01-13" / parking).read_text()
                self.assertIn("Boulevard James Wyllie" if lang == "en" else "boulevard James Wyllie", first)
                self.assertNotIn("James Wyllie", stale)
                self.assertIn("official parking directory" if lang == "en" else "annuaire officiel", stale)
                self.assertIn("theatre’s access" if lang == "en" else "stationnement du théâtre", stale)
                for html in (first, stale):
                    self.assertIn("www.anthea-antibes.fr", html)
                    self.assertIn('href="' + coast + '"', html)
                    self.assertIn('no on-site parking' if lang == "en" else 'pas de place de stationnement', html)
    
    def test_canonical_pair_and_no_new_owner(self):
        locations = [x.text for x in ElementTree.parse(SITE / "sitemap.xml").findall(".//{*}loc")]
        self.assertEqual((len(locations), len(set(locations))), (163, 163))
        for pair in (self.routes, {l:p["route"] for l,p in self.transport.items()}):
            for lang, route in pair.items():
                html = (SITE / route[1:]).read_text()
                self.assertEqual(locations.count(ORIGIN + route), 1)
                self.assertEqual(html.count('rel="canonical"'), 1)
                self.assertIn('rel="canonical" href="' + ORIGIN + route + '"', html)
                for alt, target in pair.items():
                    self.assertIn(f'hreflang="{alt}" href="{ORIGIN}{target}"', html)
