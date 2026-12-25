"""Existing rainy and no-admission owner source specificity and civil-date fallbacks."""
from datetime import date
import unittest

from build import site_manifest
from source_review_queue import report
from travel_guides import select

OWNERS=("antibes-rainy-day","free-things-to-do-antibes")
ACTIVE={
    "en":("free indoor reading stop","separate registration and subscription conditions"),
    "fr":("pause lecture tranquille et gratuite","conditions d’inscription et d’abonnement distinctes"),
}
FALLBACK={
    "en":("current visitor access and opening","current rules for reading on site"),
    "fr":("conditions d’accès des visiteurs et l’ouverture","règles à jour du réseau pour la lecture"),
}
SOURCES=("albert-camus-visitor","albert-camus-network")


class LibraryRainTests(unittest.TestCase):
    def test_actual_bilingual_scope_and_boundaries(self):
        manifest=site_manifest()
        raw=manifest["travel_guides"]
        refs={}
        for owner,guide in raw["guides"].items():
            for section in guide["sections"]:
                keys={c["source"] for c in section["claims"]}&set(SOURCES)
                if keys:
                    refs[owner]=keys
        self.assertEqual(refs,{owner:set(SOURCES) for owner in OWNERS})
        for day,active in (("2026-12-24",False),("2026-12-25",True),
                           ("2027-01-12",True),("2027-01-13",False)):
            rows,_=select(raw,manifest["travel_release"],date.fromisoformat(day),pages_source=False)
            pages={f["id"]:copies for f,copies in rows}
            for owner in OWNERS:
                for locale in ("en","fr"):
                    page=pages[owner][locale]
                    for marker in ACTIVE[locale]:
                        self.assertEqual(marker in page,active,(owner,locale,day,marker))
                    for marker in FALLBACK[locale]:
                        self.assertEqual(marker in page,not active,(owner,locale,day,marker))
                    for source in SOURCES:
                        self.assertEqual(page.count(raw["sources"][source]["url"]),1)
                    self.assertNotIn("There is no verified free indoor stop",page)
                    self.assertNotIn("neither place",page)
                    self.assertNotIn("Cet itinéraire ne propose pas de lieu intérieur",page)

    def test_existing_source_queue_includes_both_owners_and_recheck(self):
        current=report(date(2027,1,12),21)
        rows=[r for r in current["rows"] if r["source_id"] in SOURCES]
        self.assertEqual(len(rows),4)
        self.assertEqual({r["owner"] for r in rows},set(OWNERS))
        self.assertTrue(all(r["state"]=="current" and r["attention"]=="upcoming" and r["effective_expires_on"]=="2027-01-12" for r in rows))
        expired=report(date(2027,1,13),21)
        rows=[r for r in expired["rows"] if r["source_id"] in SOURCES]
        self.assertEqual(len(rows),4)
        self.assertTrue(all(r["state"]=="stale" and r["attention"]=="review_now" for r in rows))
