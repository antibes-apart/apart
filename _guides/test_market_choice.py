"""Independent festive and works review windows, stable owner and discovery."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_market_choice_export import NEW,LINKS

class MarketChoiceTests(unittest.TestCase):
    def test_scoped_evidence_and_links(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live, holidays in (("2026-12-22",True,True),("2027-01-01",True,True),
                    ("2027-01-02",True,False),("2026-12-21",False,False),("2027-01-13",False,False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["riviera-market-choice"]["current_claims"],(6 if live else 0)+int(holidays))
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    self.assertEqual("Allées de la Liberté" in html,live)
                    self.assertEqual("Monléon" in html,live)
                    self.assertEqual("25 décembre 2026" in html or "25 December 2026" in html,holidays)
                    self.assertIn("cannes.com/fr/cadre-de-vie/travaux-en-cours/marche-forville.html",html)
                    self.assertIn("www.menton.fr/Marche-des-Halles-Municipales.html",html)
                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
