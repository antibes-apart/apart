"""Cross-border rail links, Friday exception cutoffs and distinct old-town choice."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_ventimiglia_export import NEW,LINKS

class VentimigliaTests(unittest.TestCase):
    def test_scoped_evidence_and_links(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live, holidays in (("2026-12-22",True,True),("2027-01-01",True,True),
                    ("2027-01-02",True,False),("2026-12-28",True,True),("2026-12-29",True,True),("2027-01-12",True,False),("2026-12-21",False,False),("2027-01-13",False,False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                market_detail="2026-12-29" <= day <= "2027-01-12"
                self.assertEqual(report["ventimiglia-day-trip"]["current_claims"],(7 if live else 0)+int(holidays)+3*int(market_detail))
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    self.assertEqual("Passeggiata Oberdan" in html,live)
                    self.assertEqual("Piazza della Cattedrale" in html or "piazza della Cattedrale" in html,live)
                    self.assertEqual("25 décembre 2026" in html or "25 December 2026" in html,holidays)
                    self.assertIn("sncf-connect.com/train/horaires/antibes/vintimille",html)
                    self.assertIn("sncf-connect.com/train/horaires/vintimille/antibes",html)
                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    self.assertEqual("Passeggiata Felice Cavallotti" in html,market_detail)
                    self.assertEqual("Piazza della Libertà" in html,market_detail)
                    self.assertEqual(("8 h à 16 h" if path.startswith("fr/") else "08:00–16:00") in html,market_detail)
                    self.assertEqual(("8 h à 17 h" if path.startswith("fr/") else "08:00–17:00") in html,market_detail)
                    self.assertIn("modifica-agli-orari-del-mercato-del-venerdi",html)
                    self.assertIn("allegato-1-nuovo-regolamento-aree-pubbliche",html)
                    self.assertIn("ordinanza-n-59-391450",html)
                    if not market_detail:
                        self.assertIn("horaires de vente" if path.startswith("fr/") else "current selling hours",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
