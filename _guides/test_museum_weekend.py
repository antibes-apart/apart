"""Check source separation, event expiry and reciprocal discovery."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_museum_weekend_export import NEW,LINKS

class MuseumWeekendTests(unittest.TestCase):
    def test_exact_fresh_and_expired_event(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",True),("2026-12-21",False),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["riviera-museum-weekend"]["dates_current"],live)
                self.assertEqual(set(report["riviera-museum-weekend"]["decision_current"].values()),{live})
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    self.assertEqual('datetime="2027-01-30"' in html,live)
                    self.assertEqual('datetime="2027-01-31"' in html,live)
                    self.assertEqual("48 heures" in html or "48 hours" in html,live)
                    self.assertEqual("10 h 15" in html or "10:15" in html,live)
                    self.assertIn("musees-nationaux-alpesmaritimes.fr/chagall/agenda/evenement/mon-week-end-aux-musees-1",html)
                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
