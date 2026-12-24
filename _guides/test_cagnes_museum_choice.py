"""Existing Cagnes museum choice, source-review windows and bilingual fallback."""
from datetime import date
import unittest

from build import site_manifest
from source_review_queue import report
from travel_guides import select

KEY = "haut-de-cagnes-grimaldi"
SOURCES = {"cagnes-renoir": 3, "cagnes-museum-hours": 1}
FACTS = {"en": ("19 Chemin des Collettes", "Chemin Renoir", "same-day combined ticket",
                "Tuesday, 25 December and 1 January"),
         "fr": ("19 chemin des Collettes", "Chemin Renoir", "billet couplé",
                "le mardi, le 25 décembre et le 1er janvier")}
FALLBACK = {"en": "Check both museum calendars", "fr": "Vérifiez le calendrier et la dernière admission"}


class CagnesMuseumChoice(unittest.TestCase):
    def test_scoped_review_window_and_exact_owner(self):
        for day, state in [("2026-12-22", "future"), ("2026-12-23", "current"),
                           ("2027-01-12", "current"), ("2027-01-13", "stale")]:
            with self.subTest(day=day):
                rows = [r for r in report(date.fromisoformat(day), 7)["rows"]
                        if r["source_id"] in SOURCES]
                self.assertEqual({key: sum(r["source_id"] == key for r in rows) for key in SOURCES}, SOURCES)
                self.assertTrue(all(r["state"] == state and r["owner"] == KEY
                                    and r["effective_expires_on"] == "2027-01-12"
                                    and set(r["routes"]) == {"en", "fr"} for r in rows))

    def test_fresh_facts_and_stale_fallback_preserve_source(self):
        m = site_manifest()
        for day, live in [("2026-12-22", False), ("2026-12-23", True),
                          ("2027-01-12", True), ("2027-01-13", False)]:
            selected, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(day),
                                 pages_source=False)
            copy = next(copy for family, copy in selected if family["id"] == KEY)
            for locale in ("en", "fr"):
                with self.subTest(day=day, locale=locale):
                    for fact in FACTS[locale]:
                        self.assertEqual(fact in copy[locale], live)
                    self.assertEqual(FALLBACK[locale] in copy[locale], not live)
                    for url in ("https://musees.cagnes.fr/musee-renoir/",
                                "https://musees.cagnes.fr/acces-horaires/"):
                        self.assertIn(url, copy[locale])
