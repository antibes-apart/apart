"""Existing February festival choice, source-review windows and bilingual fallback."""
from datetime import date
import unittest

from build import site_manifest
from source_review_queue import report
from travel_guides import select

KEY = "antibes-month-2"
SOURCES = {"feb-carnival-programme": 2, "feb-lemon-programme": 2, "feb-lemon-access": 1}
FACTS = {"en": ("Saturday 20 February", "Sundays 14, 21 and 28 February", "Wednesday 24 February", "Thursdays 18 and 25 February"),
         "fr": ("samedi 20 février", "dimanches 14, 21 et 28 février", "mercredi 24 février", "jeudis 18 et 25 février")}
FALLBACK = {"en": "Choose a current afternoon or evening carnival session", "fr": "Choisissez une séance actuelle du carnaval"}
URLS = ("https://www.nicecarnaval.com/en/2027-edition/official-programme/",
        "https://www.fete-du-citron.com/-programme-.html",
        "https://www.fete-du-citron.com/-informations-generales-.html?lang=fr")


class FebruaryFestivalChoice(unittest.TestCase):
    def test_scoped_review_window_and_exact_owner(self):
        for day, state in [("2026-12-23", "future"), ("2026-12-24", "current"),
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
        for day, live in [("2026-12-23", False), ("2026-12-24", True),
                          ("2027-01-12", True), ("2027-01-13", False)]:
            selected, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(day),
                                 pages_source=False)
            copy = next(copy for family, copy in selected if family["id"] == KEY)
            for locale in ("en", "fr"):
                with self.subTest(day=day, locale=locale):
                    for fact in FACTS[locale]:
                        self.assertEqual(fact in copy[locale], live)
                    self.assertEqual(FALLBACK[locale] in copy[locale], not live)
                    for url in URLS:
                        self.assertIn(url, copy[locale])

    def test_family_ticket_rules_with_own_review_window(self):
        manifest=site_manifest()
        for day, live in [("2026-12-24",False),("2026-12-25",True),("2027-01-12",True),("2027-01-13",False)]:
            selected,_=select(manifest["travel_guides"],manifest["travel_release"],date.fromisoformat(day),pages_source=False)
            copy=next(copy for family,copy in selected if family["id"]==KEY)
            section=manifest["travel_guides"]["guides"][KEY]["sections"][2]
            for locale in ("en","fr"):
                for claim in section["claims"]:
                    url=manifest["travel_guides"]["sources"][claim["source"]]["url"]
                    self.assertIn(url,copy[locale])
                    self.assertIn(claim["text" if live else "fallback"][locale],copy[locale])
                    self.assertNotIn(claim["fallback" if live else "text"][locale],copy[locale])
