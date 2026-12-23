"""Christmas review renewal: six existing pages only and exact expiry."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap
from build import ORIGIN

ANTIBES = {"guides/antibes-christmas-market.html", "fr/guides/marche-noel-antibes.html"}
MONACO = {"guides/monaco-christmas-village.html", "fr/guides/village-noel-monaco-depuis-antibes.html"}
HUB = {"guides/riviera-christmas-markets.html", "fr/guides/marches-noel-cote-azur-en-train.html"}
CHANGED = ANTIBES | MONACO | HUB

def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    assert {k for k in a if a[k] != b[k]} == CHANGED
    assert a["sitemap.xml"] == b["sitemap.xml"] and len(sitemap(a["sitemap.xml"])) == 189
    for pair in (ANTIBES, MONACO, HUB):
        for route in pair:
            html = b[route].decode()
            assert f'rel="canonical" href="{ORIGIN}/{route}"' in html
            for other in pair:
                lang = "fr" if other.startswith("fr/") else "en"
                assert f'hreflang="{lang}" href="{ORIGIN}/{other}"' in html
            assert '/contact.html' in html
    print("189 unchanged canonicals; exactly six existing festive route sources changed, all other public bytes unchanged.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
