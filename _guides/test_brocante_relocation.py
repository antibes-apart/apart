"""Exact dated holiday relocation and separate one-off flea market decision."""
from datetime import date
import unittest
from build import site_manifest
from source_review_queue import report
from travel_guides import read_sources, render_claim

IDS={"antibes-brocante-directory","antibes-brocante-holiday","antibes-one-off-market-agenda"}
ROUTES={"en":"/guides/antibes-provencal-market.html","fr":"/fr/guides/marche-provencal-antibes.html"}
TITLES={"en":"Antiques stalls or a one-off flea market?","fr":"Brocante ou vide-grenier ponctuel ?"}
MARKERS={"en":("14 January 2027","16 January 2027","Fontonne","no confirmed one-off vide-grenier date"),
         "fr":("14 janvier 2027","16 janvier 2027","Fontonne","aucune date confirmée de vide-grenier ponctuel")}
STATES={"before":(date(2026,12,28),False,False,False),"current":(date(2026,12,29),True,True,True),
        "thu-last":(date(2027,1,13),True,True,True),"thu-after":(date(2027,1,14),False,True,True),
        "sat-last":(date(2027,1,15),False,True,True),"sat-after":(date(2027,1,16),False,False,True),
        "stale-all":(date(2027,1,20),False,False,False)}

class BrocanteRelocationTests(unittest.TestCase):
    def test_exact_owner_and_independent_expiry(self):
        raw=site_manifest()["travel_guides"]
        sources=read_sources(raw["sources"])
        claims=[c for sec in raw["guides"]["antibes-provencal-market"]["sections"] for c in sec["claims"] if c["source"] in IDS]
        self.assertEqual(len(claims),4)
        holiday=claims[1:3]
        self.assertEqual([c["through"] for c in holiday],["2027-01-13","2027-01-15"])
        for label,(day,thu,sat,active) in STATES.items():
            with self.subTest(label=label):
                rows=[r for r in report(day,7)["rows"] if r["source_id"] in IDS]
                self.assertEqual(len(rows),4)
                self.assertTrue(all(r["owner"]=="antibes-provencal-market" and r["routes"]==ROUTES for r in rows))
                for lang in ROUTES:
                    output=[render_claim(c,sources,lang,day,False) for c in claims]
                    for i,shown in enumerate((thu,sat)):
                        self.assertEqual(bool(output[i+1]),shown)
                        self.assertEqual(MARKERS[lang][i] in output[i+1],shown)
                    self.assertIn("Fontonne",output[0])
                    self.assertEqual(MARKERS[lang][3] in output[3],active)
                    self.assertIn(sources[claims[0]["source"]].url,output[0])
                    self.assertIn(sources[claims[3]["source"]].url,output[3])
                for row in rows:
                    if row["source_id"]=="antibes-brocante-holiday":
                        self.assertEqual(row["fallback_kind"],"withdraw")
                        if day.isoformat()>row["effective_expires_on"]:
                            self.assertEqual(row["attention"],"historical_scope_ended")
