"""Two distinct rail operators, stations, seasonal programmes and current substitutions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_inland_rail_export import NEW,LINKS

class InlandRailTests(unittest.TestCase):
    def test_scoped_evidence_and_links(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live, tickets in (("2026-12-21",False,False),("2026-12-22",True,False),("2026-12-24",True,False),("2026-12-25",True,True),("2027-01-12",True,True),("2027-01-13",False,False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["riviera-inland-rail-choice"]["current_claims"],(12 if live else 0)+(7 if tickets else 0))
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    for en,fr in (("4 bis rue Alfred Binet","4 bis rue Alfred Binet"),
                                  ("first half of 2027","premier semestre 2027"),
                                  ("Specific 2027 steam dates are not established","Les dates précises de vapeur pour 2027 ne sont pas établies"),
                                  ("substituted by coach","substituée en autocar")):
                        self.assertEqual((fr if path.startswith("fr/") else en) in html,live)
                    for en,fr in (("station ticket machines","distributeurs en gare SNCF"),
                                  ("individual journey tickets","billets unitaires"),
                                  ("CP fare calculator for your actual stations","calculateur tarifaire CP pour vos gares réelles"),
                                  ("by the conductor aboard its regular trains","auprès du chef de train à bord de ses trains réguliers")):
                        self.assertEqual((fr if path.startswith("fr/") else en) in html,tickets)
                    for url in ("https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/services-contacts/questions-reponses",
                                "https://www.cpzou.fr/boutique-en-ligne/",
                                "https://www.cpzou.fr/infos/tarif/",
                                "https://www.cpzou.fr/actualites/cp-zou-avec-lignes-dazur/"):
                        self.assertEqual(html.count(f'href="{url}"'),1)
                    section=manifest["travel_guides"]["guides"]["riviera-inland-rail-choice"]["sections"][2]
                    locale="fr" if path.startswith("fr/") else "en"
                    for claim in section["claims"]:
                        url=manifest["travel_guides"]["sources"][claim["source"]]["url"]
                        self.assertEqual(html.count(f'href="{url}"'),1)
                        self.assertIn(claim["text" if tickets else "fallback"][locale],html)
                        self.assertNotIn(claim["fallback" if tickets else "text"][locale],html)
                    if not tickets:
                        self.assertIn("modalités actuelles d’achat et de validation SNCF" if path.startswith("fr/") else "current SNCF ticket purchase and validation rules",html)
                    self.assertIn("sncf-connect.com/train/horaires/antibes/nice",html)
                    self.assertIn("sncf-connect.com/train/horaires/nice/antibes",html)
                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
