"""Verify the exact two existing Cagnes files; all other public bytes unchanged."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap
from build import ORIGIN

PATHS = {"guides/day-trip-haut-de-cagnes-grimaldi-from-antibes.html",
         "fr/guides/excursion-haut-de-cagnes-grimaldi-depuis-antibes.html"}

def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(b["sitemap.xml"])) == 191
    for route in PATHS:
        assert ORIGIN + "/" + route in sitemap(b["sitemap.xml"])
        assert b[route].count(b'data-enquiry-surface="guide"') == a[route].count(b'data-enquiry-surface="guide"') == 1
    print("Two existing museum decision routes only, 191 canonical sitemap and all other public bytes unchanged.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
