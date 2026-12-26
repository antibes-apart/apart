"""Ensure the only public delta is the four existing bilingual owners."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap
from build import ORIGIN

PATHS = {"guides/picasso-museum-antibes.html", "fr/guides/picasso-museum-antibes.html",
         "guides/antibes-in-january.html", "fr/guides/antibes-en-janvier.html"}

def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(b["sitemap.xml"])) == 199
    for route in PATHS:
        assert ORIGIN + "/" + route in sitemap(b["sitemap.xml"])
        assert b[route].count(b'data-enquiry-surface="guide"') == a[route].count(b'data-enquiry-surface="guide"') == 1
    print("Four existing Picasso/January routes only; all other export bytes and 199-URL sitemap unchanged.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
