"""Prove the two existing week owners are the only changed public files."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

PATHS = {
    "guides/seven-day-antibes-coast-markets-itinerary.html",
    "fr/guides/semaine-antibes-littoral-marches-itineraire.html",
}


def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"])) == 163
    print("Two existing canonical owners enriched; unchanged 163-route sitemap and all other public bytes.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
