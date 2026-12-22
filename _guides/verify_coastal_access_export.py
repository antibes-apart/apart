"""Exact public delta: four existing owners only, same sitemap and protected files."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

PATHS = {
    "guides/cap-antibes-coastal-path.html",
    "fr/guides/cap-antibes-coastal-path.html",
    "guides/antibes-car-or-public-transport.html",
    "fr/guides/antibes-voiture-ou-transports.html",
}

def verify(before, after):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    changed={k for k in a if a[k]!=b[k]}
    assert changed==PATHS, changed
    assert a["sitemap.xml"]==b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"]))==163
    print("Four existing bilingual pages enriched; no other public files changed; 163 canonicals.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
