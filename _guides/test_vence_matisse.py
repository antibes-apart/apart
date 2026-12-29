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

    def test_chapel_sessions_are_scoped_and_monday_remains_uncertain(self):
        for day, live in (("2026-12-28", False), ("2026-12-29", True),
                          ("2027-01-12", True), ("2027-01-13", False)):
            pages = self.render(day)
            for locale in ("en", "fr"):
                with self.subTest(day=day, locale=locale):
                    html = pages[locale]
                    time = "10:00–11:30" if locale == "en" else "10 h à 11 h 30"
                    conflict = "mention Monday" if locale == "en" else "mentionne aussi le lundi"
                    fallback = ("Confirm the chapel’s current visitor sessions" if locale == "en"
                                else "Confirmez auprès de la chapelle les créneaux de visite actuels")
                    self.assertEqual(time in html, live)
                    self.assertEqual(conflict in html, live)
                    self.assertEqual(fallback in html, not live)
                    self.assertIn("https://www.explorenicecotedazur.com/culture/chapelle-du-rosaire/", html)
