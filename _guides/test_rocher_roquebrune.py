from datetime import date
import unittest

from build import site_manifest
from guide_discovery import group_register
from travel_guides import select


class HeritageChoices(unittest.TestCase):
    def test_dated_facts_expire_in_both_locales(self):
        m = site_manifest()
        known = {
            "monaco-rocher-visits": {
                "en": ("currently closed", "spring 2027", "Place de la Visitation"),
                "fr": ("actuellement fermées", "printemps 2027", "place de la Visitation"),
            },
            "roquebrune-castle-cap-moderne": {
                "en": ("season ending in October", "Le Lavoir", "Cap-Martin-Roquebrune"),
                "fr": ("terminée en octobre", "Le Lavoir", "Cap-Martin-Roquebrune"),
            },
        }
        for day in ("2026-12-16", "2026-12-17", "2027-01-12", "2027-01-13"):
            rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(day), pages_source=False)
            selected = {family["id"]: copy for family, copy in rows}
            active = "2026-12-17" <= day <= "2027-01-12"
            for key, locales in known.items():
                self.assertEqual(group_register()[key], "trips")
                for lang, tokens in locales.items():
                    page = selected[key][lang]
                    self.assertEqual("<time " in page, active)
                    for token in tokens:
                        self.assertEqual(token in page, active, (key, day, lang, token))
