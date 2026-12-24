"""Verify the exact two existing February files; all other public bytes unchanged."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap
from build import ORIGIN

PATHS = {"guides/antibes-in-february.html",
         "fr/guides/antibes-en-fevrier.html"}

def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(b["sitemap.xml"])) == 195
    for route in PATHS:
        assert ORIGIN + "/" + route in sitemap(b["sitemap.xml"])
        assert b[route].count(b'data-enquiry-surface="guide"') == a[route].count(b'data-enquiry-surface="guide"') == 1
    print("Two existing February seasonal decision routes only, 195 canonical sitemap and all other public bytes unchanged.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
