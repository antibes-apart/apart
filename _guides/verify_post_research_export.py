"""Verify contextual links change only six already-owned localized source pages."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

PATHS = {
    "guides/antibes-in-february.html", "fr/guides/antibes-en-fevrier.html",
    "guides/french-riviera-without-car-ter.html", "fr/guides/cote-azur-sans-voiture-ter.html",
    "guides/seven-day-antibes-coast-markets-itinerary.html", "fr/guides/semaine-antibes-littoral-marches-itineraire.html",
}


def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"])) == 163
    for path in delta:
        assert b[path].count(b'class="post-research-link"') == 1
    print("Six links, six existing bilingual pages; unchanged 163-route sitemap and all other public bytes.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
