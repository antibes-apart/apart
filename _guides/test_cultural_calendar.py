"""Validate the existing five-day owner's bounded calendar table and review queue."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from museum_admission import inject
from source_review_queue import report

PAGES = {"en": "/guides/five-day-cultural-antibes-itinerary.html",
         "fr": "/fr/guides/itineraire-culturel-5-jours-antibes.html"}
FACTS = {"en": ("regular closure on Monday", "regular closure on Tuesday",
                "does not resolve a Tuesday closure", "Monday and Tuesday closures from October through March",
                "Monday closure outside July and August"),
         "fr": ("fermeture hebdomadaire le lundi", "fermeture hebdomadaire du musée Magnelli le mardi",
                "une fermeture du mardi", "fermetures le lundi et le mardi d’octobre à mars",
                "fermeture le lundi hors juillet et août")}
FALLBACK = {"en": "Check the municipal Picasso calendar", "fr": "Vérifiez le calendrier municipal du musée Picasso"}
SOURCE_IDS = {"calendar-picasso", "calendar-magnelli", "calendar-matisse", "calendar-mougins", "calendar-cannes"}

class CulturalCalendar(unittest.TestCase):
    def test_scoped_table_and_source_queue(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day,state in (("2026-12-22","future"),("2026-12-23","current"),
                              ("2027-01-12","current"),("2027-01-13","stale")):
                live=state=="current"
                with self.subTest(day=day):
                    out=Path(work)/day
                    result=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                    queue=report(date.fromisoformat(day),7)
                    rows=[r for r in queue["rows"] if r["source_id"] in SOURCE_IDS]
                    self.assertEqual(len(rows),5)
                    self.assertEqual({r["source_id"] for r in rows}, SOURCE_IDS)
                    self.assertTrue(all(r["state"]==state and r["owner"]=="five-day-cultural-stay"
                                        and r["context"].startswith("calendar/claim-")
                                        and r["effective_expires_on"]=="2027-01-12" for r in rows))
                    self.assertEqual(result["museum_admission"]["five-day-cultural-stay"]["current_claims"],
                                     8 if live else 3 if state=="future" else 0)
                    for lang,route in PAGES.items():
                        h=(out/route[1:]).read_text()
                        self.assertEqual(h.count('<table class="travel-choices"'),1)
                        self.assertEqual(h.count('<th scope="row">'),5)
                        self.assertEqual(h.count('class="stay-day"'),5)
                        self.assertEqual(h.count('class="stay-tools"'),1)
                        self.assertEqual(h.count('data-enquiry-surface="guide"'),1)
                        self.assertIn(f'rel="canonical" href="{ORIGIN}{route}"',h)
                        for alt,path in PAGES.items():
                            self.assertIn(f'hreflang="{alt}" href="{ORIGIN}{path}"',h)
                        table=h.split('<table class="travel-choices"',1)[1].split('</table>',1)[0]
                        for fact in FACTS[lang]:
                            self.assertEqual(fact in table,live)
                        self.assertEqual(FALLBACK[lang] in table,not live)
                        for key in SOURCE_IDS:
                            self.assertIn(manifest["museum_admission"]["sources"][key]["url"],table)

    def test_calendar_rejects_duplicate_label_unknown_source_and_other_owner(self):
        cfg=site_manifest()["museum_admission"]
        bad=deepcopy(cfg)
        bad["modules"][0]["calendar"]["claims"][1]["label"]["fr"]=bad["modules"][0]["calendar"]["claims"][0]["label"]["fr"]
        with self.assertRaisesRegex(ValueError,"Duplicate calendar visit"):
            inject(bad,[],date(2026,12,23),pages_source=False)
        bad=deepcopy(cfg)
        bad["modules"][0]["calendar"]["claims"][1]["source"]="unverified"
        with self.assertRaisesRegex(ValueError,"Calendar row needs a source"):
            inject(bad,[],date(2026,12,23),pages_source=False)
        bad=deepcopy(cfg)
        bad["modules"][1]["calendar"]=bad["modules"][0].pop("calendar")
        with self.assertRaisesRegex(ValueError,"bounded existing cultural itinerary"):
            inject(bad,[],date(2026,12,23),pages_source=False)
