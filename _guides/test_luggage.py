"""Airport, staffed station storage and off-site partner retrieval decision."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_luggage_export import NEW,LINKS

class LuggageTests(unittest.TestCase):
    def test_scoped_evidence_and_links(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",True),("2027-01-12",True),("2026-12-21",False),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["riviera-luggage-storage"]["current_claims"],7 if live else 0)
                for path in NEW:
                    html=(out/path).read_text()
                    for marker in (("19 €", "21 €", "8 h à 21 h") if path.startswith("fr/") else ("€19", "€21", "08:00 to 21:00")):
                        self.assertEqual(marker in html, live)
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    for en,fr in (("deposit receipt","bulletin de dépôt"),
                                  ("east hall","hall Est"),("handing bags over at the address","remise des bagages à l’adresse"),
                                  ("open around the clock","ouvert à toute heure")):
                        self.assertEqual((fr if path.startswith("fr/") else en) in html,live)
                    for url in ("nice.aeroport.fr/services/services-pratiques/consigne-a-bagages",
                                "garesetconnexions.sncf/fr/gares-services/nice/services-commerces/consignes-bag-mobile",
                                "garesetconnexions.sncf/fr/gares-services/antibes/services-commerces/consignes-partenaires"):
                        self.assertIn(url,html)
                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
