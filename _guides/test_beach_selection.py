"""Existing local beach owners: source-specific expiry and typed public inventory."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree

from build import ORIGIN, SITE, build, eligible_data, site_manifest

class BeachSelection(TestCase):
    def setUp(self):
        self.m = site_manifest()
        self.c = self.m["beach_choices"]
        self.paths = {lang:p["route"] for lang,p in self.c["page"]["locales"].items()}

    def test_exact_inventory_rows_and_review_fallback(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            before, fresh, stale = (root/name for name in ("before","fresh","stale"))
            for folder, day in ((before,date(2026,12,21)),(fresh,date(2026,12,22)),(stale,date(2027,1,13))):
                build(folder,self.m,eligible_data(day),release_requested=True,render_pages=True)
            for lang,path in self.paths.items():
                current=(fresh/path[1:]).read_text()
                expired=(stale/path[1:]).read_text()
                prior=(before/path[1:]).read_text()
                self.assertEqual(current.count('<table class="travel-choices"'),4)
                for html in (current, expired, prior):
                    self.assertEqual(html.count('<table class="travel-choices"'),4)
                    self.assertIn("PLAGE DE LA SALIS 1",html)
                    self.assertIn("PLAGE DE LA SALIS 2",html)
                    self.assertIn("baignades.sante.gouv.fr",html)
                    self.assertIn("www.envibus.fr/le-reseau/ligne/ligne-14",html)
                    fontonne=html.split("<h3>Fontonne</h3>",1)[1].split("</article>",1)[0]
                    self.assertIn("Toilets: unreported" if lang=="en" else "WC : non renseigné",fontonne)
                    self.assertNotIn("Toilets absent" if lang=="en" else "WC absents",fontonne)
                    salis=html.split("<h3>Salis</h3>",1)[1].split("</article>",1)[0]
                    self.assertEqual(salis.count("Showers listed: 2" if lang=="en" else "Douches recensées : 2"),2)
                    self.assertNotIn("Showers listed: 4" if lang=="en" else "Douches recensées : 4",salis)
                    self.assertIn("Accessibility: unreported" if lang=="en" else "Accessibilité : non renseigné",salis)
                for marker in (("July–August","Parking du Ponteil","Porte Marine") if lang=="en" else
                               ("juillet et août","Parking du Ponteil","Porte Marine")):
                    self.assertIn(marker,current)
                    self.assertNotIn(marker,expired)
                    self.assertNotIn(marker,prior)
                self.assertIn("no supervision today is claimed" if lang=="en" else "aucune surveillance du jour",expired)

    def test_existing_owner_and_contextual_links(self):
        locations=[item.text for item in ElementTree.parse(SITE/"sitemap.xml").findall(".//{*}loc")]
        self.assertEqual((len(locations),len(set(locations))),(189,189))
        for lang,path in self.paths.items():
            html=(SITE/path[1:]).read_text()
            self.assertEqual(locations.count(ORIGIN+path),1)
            self.assertIn(f'rel="canonical" href="{ORIGIN}{path}"',html)
            self.assertEqual(html.count('rel="canonical"'),1)
            for locale,alt in self.paths.items():
                self.assertIn(f'hreflang="{locale}" href="{ORIGIN}{alt}"',html)
            facilities=("/guides/antibes-public-beach-facilities.html" if lang=="en" else
                        "/fr/guides/plages-publiques-antibes-equipements.html")
            self.assertIn(f'href="{facilities}"',html)
            f=(SITE/facilities[1:]).read_text()
            self.assertIn(f'href="{path}"',f)
            self.assertIn("la-handiplage-dantibes",f)
            self.assertIn("registration validation" if lang=="en" else "validation de l’inscription",f)
