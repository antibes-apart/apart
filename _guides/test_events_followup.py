"""Check the bilingual home links to the existing Cannes guide."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class HomeEventLinks(unittest.TestCase):
    def test_featured_film_links_have_existing_targets(self):
        home = (ROOT / "index.html").read_text()
        for lang, path in (("en", "/guides/cannes-film-festival-from-antibes.html"),
                           ("fr", "/fr/guides/festival-cannes-depuis-antibes.html")):
            self.assertEqual(home.count('href="' + path + '"'), 1)
            self.assertIn('class="featured-event-guide" lang="' + lang + '"', home)
            self.assertTrue((ROOT / path.lstrip("/")).is_file())

if __name__ == "__main__":
    unittest.main()
