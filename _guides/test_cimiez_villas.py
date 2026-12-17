import unittest
from datetime import date

from build import site_manifest
from guide_discovery import group_register
from travel_guides import select


class CulturalDayTrips(unittest.TestCase):
    def copy(self, day):
        m = site_manifest()
        rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(day), pages_source=False)
        return {family["id"]: copy for family, copy in rows}

    def test_decisions_cover_both_locales_and_expire_only_on_a_build(self):
        keys = {
            "nice-cimiez-museums": {"en": ("regular closing day", "Cemenelum", "Deloye/Dubouchage"), "fr": ("fermeture habituelle", "Cemenelum", "Deloye/Dubouchage")},
            "beaulieu-cap-ferrat-villas": {"en": ("lists a combined ticket", "Passable / Rothschild"), "fr": ("présente un billet jumelé", "Passable / Rothschild")},
        }
        for day in ("2026-12-17", "2027-01-12", "2026-12-16", "2027-01-13"):
            result = self.copy(day)
            active = "2026-12-17" <= day <= "2027-01-12"
            for key, locales in keys.items():
                self.assertEqual(group_register()[key], "trips")
                for lang, words in locales.items():
                    html = result[key][lang]
                    self.assertIn("sncf-connect.com", html)
                    for word in words:
                        self.assertEqual(word in html, active, (day, key, lang, word))
                    self.assertEqual("<time " in html, active)
