"""The existing facilities owner answers jellyfish-notice intent, not live sightings."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from html import escape

PATHS={"en":"guides/antibes-public-beach-facilities.html",
       "fr":"fr/guides/plages-publiques-antibes-equipements.html"}
IDS=("jellyfish-municipal-notices","beach-flag-regulations")
MARKERS={"en":("large arrivals are reported at beach rescue posts","Purple is not a jellyfish-specific alert","This guide has no live sightings"),
         "fr":("arrivées importantes sont signalées auprès des postes de secours","Le violet ne signale donc pas exclusivement les méduses","Ce guide ne diffuse pas d’observations en direct")}
STALE={"en":("For jellyfish, consult the municipality","the absence of an alert here is not a clearance"),
       "fr":("Pour les méduses, consultez la commune","l’absence d’alerte sur ce guide ne vaut pas autorisation")}
UNCHANGED=("guides/antibes-sand-or-pebble-beaches.html","fr/guides/plages-antibes-sable-ou-galets.html",
           "guides/antibes-map.html","fr/guides/carte-antibes.html")

class JellyfishNoticeTests(unittest.TestCase):
    def test_exact_owner_date_boundaries_and_safe_fallback(self):
        manifest=site_manifest()
        sources=manifest["beach_choices"]["sources"]
        with TemporaryDirectory() as tmp:
            for day,active in [(date(2026,12,28),False),(date(2026,12,29),True),
                               (date(2027,1,12),True),(date(2027,1,13),False)]:
                with self.subTest(day=day):
                    out=Path(tmp)/day.isoformat()
                    report=build(out,manifest,eligible_data(day),release_requested=True,render_pages=True)
                    for lang,path in PATHS.items():
                        body=(out/path).read_text()
                        block=body.split('<div class="beach-supervision">',1)[1].split('</div>',1)[0]
                        for source in IDS:
                            self.assertEqual(block.count(escape(sources[source]["url"])),1)
                            self.assertEqual(report["beach_choices"]["sources"][source]["current"],active)
                            self.assertTrue(report["beach_choices"]["sources"][source]["dated_public_claim"])
                        for marker in MARKERS[lang][:2]:
                            self.assertEqual(marker in block,active)
                        self.assertIn(MARKERS[lang][2],block)
                        for marker in STALE[lang]:
                            self.assertEqual(marker in block,not active)
                    for path in UNCHANGED:
                        body=(out/path).read_text()
                        self.assertNotIn(sources[IDS[0]]["url"],body)
                        self.assertNotIn(sources[IDS[1]]["url"],body)

if __name__ == "__main__":
    unittest.main()
