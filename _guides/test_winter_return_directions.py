"""Rail direction is correct in original and expired winter review states."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, site_manifest

ROUTES={"guides/nice-carnival.html":"nice","fr/guides/carnaval-nice-depuis-antibes.html":"nice","guides/menton-lemon-festival.html":"menton","fr/guides/fete-citron-menton-depuis-antibes.html":"menton","guides/monte-carlo-rally.html":"monaco","fr/guides/rallye-monte-carlo-depuis-antibes.html":"monaco"}
STATES={"fresh":"2026-12-18","current":"2026-12-29","expired":"2026-12-30","last-decision":"2027-01-12","stale":"2027-01-13"}

class ReturnDirectionTests(unittest.TestCase):
    def test_exact_links_in_all_windows(self):
        manifest=site_manifest()
        with TemporaryDirectory() as tmp:
            for label,ds in STATES.items():
                target=Path(tmp)/label
                build(target,manifest,eligible_data(date.fromisoformat(ds)),release_requested=True,render_pages=True)
                for route,city in ROUTES.items():
                    body=(target/route).read_text()
                    self.assertEqual(body.count(f'https://www.sncf-connect.com/train/horaires/{city}/antibes'),1)
                    self.assertNotIn(f'https://www.sncf-connect.com/train/horaires/antibes/{city}',body)
