from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class VenceMatisse(unittest.TestCase):
    def render(self, iso):
        m = site_manifest()
        rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(iso), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == "vence")

    def test_short_turns_do_not_survive_expired_transport_source(self):
        fresh = self.render("2026-12-16")
        stale = self.render("2027-01-13")
        for locale in ("en", "fr"):
            for part in ("Le Gué" if locale == "en" else "Gué", "Shopping Promenade", "Halte Routière de l’Ara"):
                self.assertIn(part, fresh[locale])
                self.assertNotIn(part, stale[locale])
            self.assertIn("autourdemoi.lignesdazur.com", stale[locale])
            self.assertIn("day-trip-saint-paul-de-vence" if locale == "en" else "excursion-saint-paul-de-vence",
                          stale[locale])
