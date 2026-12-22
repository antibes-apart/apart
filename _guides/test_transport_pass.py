"""Evidence expiry, canonical uniqueness and reciprocal discovery for regional passes."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, site_manifest, ORIGIN
from verify_transport_pass_export import NEW, LINKS

class TransportPassTests(unittest.TestCase):
    def test_expiry_keeps_evergreen_practical_choices(self):
        manifest=site_manifest()
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for day, expected in ((date(2026,12,22),True),(date(2027,1,13),False),(date(2026,12,21),False)):
                out=root/day.isoformat()
                report=build(out,manifest,eligible_data(day),release_requested=True,render_pages=True)
                self.assertEqual(report["riviera-transport-pass"]["current_claims"],4 if expected else 0)
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        locale="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{locale}" href="{ORIGIN}/{alt}"',html)
                    self.assertEqual("Menton-Garavan" in html,expected)
                    self.assertEqual("Vautrin" in html,expected)
                    self.assertEqual("SudAzur Explore" in html,expected)
                    self.assertIn('pass-sudazur-explore',html)
                    self.assertIn('nice.aeroport.fr/acces/transports-en-commun',html)
                    self.assertIn('href="/'+path+'"', (out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                for path in LINKS:
                    html=(out/path).read_text()
                    target=next(p for p in NEW if p.startswith("fr/")==path.startswith("fr/"))
                    self.assertEqual(html.count(f'href="/{target}"'),1)
