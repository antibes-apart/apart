"""Existing map distinguishes congress, theatre and technology park destinations."""
from datetime import date
import unittest
from build import site_manifest
from source_review_queue import report
from travel_guides import read_sources, render_claim

IDS={"map-antipolis-congress","map-antipolis-access","map-anthea-theatre","map-sophia-technopole","map-sophia-bus-a"}
ROUTES={"en":"/guides/antibes-map.html","fr":"/fr/guides/carte-antibes.html"}
TITLES={"en":"Antipolis congress centre, Anthéa theatre or Sophia Antipolis?","fr":"Antipolis Palais des Congrès, théâtre Anthéa ou Sophia Antipolis ?"}
MARKERS={"en":("60 Chemin des Sables","nearby regional rail stop","260 Avenue Jules Grec","Stade nautique","technology park spanning several municipalities","via Weisweiller"),
         "fr":("60 chemin des Sables","gare TER proche","260 avenue Jules Grec","Stade nautique","technopole répartie sur plusieurs communes","via Weisweiller")}
STATES={"before":(date(2026,12,28),False),"current":(date(2026,12,29),True),
        "last-day":(date(2027,1,19),True),"stale-venues":(date(2027,1,20),False)}

class VenueMapTests(unittest.TestCase):
    def test_exact_owner_date_and_sources(self):
        raw=site_manifest()["travel_guides"]
        sources=read_sources(raw["sources"])
        claims=[c for sec in raw["guides"]["antibes-map-orientation"]["sections"] for c in sec["claims"] if c["source"] in IDS]
        self.assertEqual(len(claims),5)
        for label,(day,active) in STATES.items():
            with self.subTest(label=label):
                rows=[r for r in report(day,7)["rows"] if r["source_id"] in IDS]
                self.assertEqual(len(rows),5)
                self.assertEqual({r["owner"] for r in rows},{"antibes-map-orientation"})
                self.assertTrue(all(r["routes"]==ROUTES and r["fallback_kind"]=="fallback" and r["effective_expires_on"]=="2027-01-19" for r in rows))
                for lang in ROUTES:
                    output="".join(render_claim(c,sources,lang,day,False) for c in claims)
                    for marker in MARKERS[lang]:
                        self.assertEqual(marker in output,active)
                    for source in IDS:
                        self.assertIn(sources[source].url,output)
