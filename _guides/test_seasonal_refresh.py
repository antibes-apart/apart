"""Exercise the overlapping review windows without reliving an unrelated dated claim."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from winter import approved


class SeasonalRefreshTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()
        self.raw = self.manifest["winter"]
        self.release = self.manifest["winter_release"]

    def test_scoped_renewal_refuses_another_event_or_unsafe_window(self):
        bad = deepcopy(self.release)
        renew = bad["renewals"]["mandelieu-mimosa-festival"]
        renew["nice-rules"] = next(iter(renew.values()))
        with self.assertRaisesRegex(ValueError, "approved event"):
            approved(self.raw, bad, date(2026, 12, 22))
        bad = deepcopy(self.release)
        bad["renewals"]["mandelieu-mimosa-festival"]["mimosa"]["expires_on"] = "2027-02-11"
        with self.assertRaisesRegex(ValueError, "window"):
            approved(self.raw, bad, date(2026, 12, 22))

    def test_review_boundaries_and_same_language_planning(self):
        paths = self.release["routes"]
        with TemporaryDirectory() as tmp:
            for day, mimosa_live, nice_live, renewed in (
                (date(2026, 12, 18), True, True, False),
                (date(2026, 12, 22), True, True, True),
                (date(2026, 12, 30), True, False, True),
                (date(2027, 1, 5), True, True, True),
                (date(2027, 1, 6), False, True, True),
            ):
                target = Path(tmp) / str(day)
                report = build(target, self.manifest, eligible_data(day), release_requested=True, render_pages=True)
                self.assertEqual(report["mandelieu-mimosa-festival"]["evidence_eligible"], mimosa_live)
                # Programme dates are renewed, but access and return sources remain stale.
                nice_access_current = nice_live and day <= date(2026, 12, 29)
                self.assertEqual(report["nice-carnival"]["evidence_eligible"], nice_access_current)
                for lang in ("en", "fr"):
                    def read(owner):
                        return (target / paths[owner][lang].lstrip("/")).read_text()
                    mimosa, nice = map(read, ("mandelieu-mimosa-festival", "nice-carnival"))
                    self.assertEqual('datetime="2027-02-10"' in mimosa, mimosa_live)
                    self.assertEqual('datetime="2027-02-10"' in nice, mimosa_live)
                    self.assertEqual('datetime="2027-02-09"' in nice, nice_live)
                    self.assertEqual('datetime="2027-02-13"' in read("menton-lemon-festival"), nice_live)
                    self.assertIn("horaires/mandelieu-la-napoule/antibes", mimosa)
                    self.assertNotIn("horaires/antibes/mandelieu-la-napoule", mimosa)
                    self.assertIn('class="winter-ticket-choice"', mimosa)
                    self.assertIn('href="https://boutique.mandelieu-tourisme.com/fete-mimosa.html"', mimosa)
                    week = "/guides/seven-day-antibes-coast-markets-itinerary.html" if lang == "en" else "/fr/guides/semaine-antibes-littoral-marches-itineraire.html"
                    self.assertIn(f'href="{week}"', mimosa)
                    april = (target / ("guides/antibes-in-april.html" if lang == "en" else "fr/guides/antibes-en-avril.html")).read_text()
                    self.assertIn(f'href="{week}"', april)
                    self.assertIn("jardin-thuret.hub.inrae.fr", april)
                    self.assertIn("1991", april)
                    self.assertIn('rel="canonical"', april)
                    self.assertIn('hreflang="en"', april)
                    self.assertIn('hreflang="fr"', april)
