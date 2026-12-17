from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class GaravanGardenDay(unittest.TestCase):
    def render(self, iso):
        m = site_manifest()
        rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(iso), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == "menton-garavan-gardens")

    def test_visit_and_access_policy_uses_source_window(self):
        for day in ("2026-12-17", "2027-01-12"):
            current = self.render(day)
            self.assertIn("guided only", current["en"])
            self.assertIn("uniquement en visite guidée", current["fr"])
            self.assertIn("difficult for visitors with motor disabilities", current["en"])
            self.assertIn("difficilement accessible", current["fr"])
            for locale in ("en", "fr"):
                self.assertIn("Ventimiglia" if locale == "en" else "Vintimille", current[locale])
                self.assertIn("boutique.menton-riviera-merveilles.fr", current[locale])
        for day in ("2026-12-16", "2027-01-13"):
            old = self.render(day)
            for locale in ("en", "fr"):
                self.assertNotIn("Blasco Ibáñez", old[locale])
                self.assertNotIn("Ventimiglia" if locale == "en" else "Vintimille", old[locale])
                self.assertIn("boutique.menton-riviera-merveilles.fr", old[locale])
                self.assertIn("www.garesetconnexions.sncf", old[locale])
