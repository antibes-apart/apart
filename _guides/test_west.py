from datetime import date
import unittest

from build import site_manifest
from guide_discovery import group_register
from travel_guides import select


class WesternHeritageChoices(unittest.TestCase):
    def test_operational_facts_expire_in_both_locales(self):
        m = site_manifest()
        known = {
            "cannes-suquet-vieux-port": ("Navette du Suquet", "Cannes La Bocca"),
            "frejus-roman-cloister": ("Saint-Raphaël Valescure",),
        }
        for day in ("2026-12-17", "2026-12-18", "2027-01-12", "2027-01-13"):
            rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(day), pages_source=False)
            selected = {family["id"]: copy for family, copy in rows}
            active = "2026-12-18" <= day <= "2027-01-12"
            for key, tokens in known.items():
                self.assertEqual(group_register()[key], "trips")
                for lang, page in selected[key].items():
                    self.assertEqual("<time " in page, active)
                    for token in tokens:
                        self.assertEqual(token in page, active, (key, day, lang, token))
