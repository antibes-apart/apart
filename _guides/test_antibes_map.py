"""Local map intent has a native bilingual owner, current claims and durable fallback."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import ORIGIN,build,eligible_data,parse_date,site_manifest
from verify_antibes_map_export import NEW,LINKS

MARKERS = (("once per day per vehicle","une seule fois par jour et par véhicule"),
           ("48-hour limit","limite de 48 heures"),
           ("Place Pierre Sémard","place Pierre Sémard"),
           ("Pré-des-Pêcheurs","Pré-des-Pêcheurs"),
           ("controlled bollards","bornes d’accès"),
           ("Gravette is the harbour-side beach","La Gravette se situe du côté du port"))

class AntibesMapTests(unittest.TestCase):
    def test_exact_owner_current_sources_and_fail_closed(self):
        manifest=site_manifest()
        g=manifest["travel_guides"]["guides"]["antibes-map-orientation"]
        claims=[claim for section in g["sections"] for claim in section["claims"]]
        added={"map-antipolis-congress","map-antipolis-access","map-anthea-theatre","map-sophia-technopole","map-sophia-bus-a"}
        original=[claim for claim in claims if claim["source"] not in added]
        self.assertEqual(len(original),12)
        self.assertEqual(len(claims)-len(original),5)
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-24",False),("2026-12-25",True),("2027-01-12",True),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["antibes-map-orientation"]["current_claims"],len(original)*live + 5*("2026-12-29" <= day <= "2027-01-19"))
                for path in NEW:
                    locale="fr" if path.startswith("fr/") else "en"
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    for en,fr in MARKERS:
                        self.assertEqual((fr if locale=="fr" else en) in html,live)
                    from html import escape
                    for claim in original:
                        source=manifest["travel_guides"]["sources"][claim["source"]]["url"]
                        self.assertIn(source,html)
                        self.assertIn(escape(claim["text" if live else "fallback"][locale]),html)
                        self.assertNotIn(escape(claim["fallback" if live else "text"][locale]),html)
                    self.assertNotIn("<iframe",html)
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)

if __name__=="__main__":
    unittest.main()
