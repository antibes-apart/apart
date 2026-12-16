from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class NovemberGuide(unittest.TestCase):
    def render(self, iso):
        manifest = site_manifest()
        rows, _ = select(manifest["travel_guides"], manifest["travel_release"],
                         date.fromisoformat(iso), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == "antibes-month-11")

    def test_weather_recognizes_each_complete_station_series(self):
        for day in ("2026-12-16", "2027-01-13"):
            view = self.render(day)
            for locale, temperature, rainfall in (("en", "13.3", "140.3"), ("fr", "13,3", "140,3")):
                for value in ("06088001", "06004002", "1991–2020", temperature, rainfall):
                    self.assertIn(value, view[locale])

    def test_expired_holiday_rules_are_not_disclosed(self):
        fresh = self.render("2026-12-16")
        stale = self.render("2027-01-13")
        for locale, closed, uncertain in (
            ("en", "Posidonia closed on both November 1 and November 11", "does not confirm November 11"),
            ("fr", "Posidonia ferme les 1er et 11 novembre", "ne confirme pas le 11 novembre"),
        ):
            for text in (closed, uncertain):
                self.assertIn(text, fresh[locale])
                self.assertNotIn(text, stale[locale])
