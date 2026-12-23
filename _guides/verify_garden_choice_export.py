"""Exact public delta for the independent regional garden choice."""
from pathlib import Path
import re
import sys
from verify_travel_export import files, sitemap, split_about
from build import ORIGIN

NEW = {"guides/french-riviera-garden-day-trips.html",
       "fr/guides/excursions-jardins-cote-azur.html"}
LINKS = {"guides/day-trip-menton-garavan-gardens-from-antibes.html",
         "fr/guides/excursion-jardins-menton-garavan-depuis-antibes.html",
         "guides/day-trip-riviera-villas-from-antibes.html",
         "fr/guides/excursion-villas-kerylos-ephrussi-depuis-antibes.html",
         "guides/french-riviera-family-nature-science.html",
         "fr/guides/cote-azur-famille-nature-sciences.html"}

def verify(before, after):
    a, b = files(before), files(after)
    assert b.keys() - a.keys() == NEW and not a.keys() - b.keys()
    assert {key for key in a if a[key] != b[key]} == LINKS | {"about.html", "sitemap.xml"}
    old, new = sitemap(a["sitemap.xml"]), sitemap(b["sitemap.xml"])
    assert (len(old), len(new)) == (187, 189)
    assert new - old == {ORIGIN + "/" + x for x in NEW} and not old - new
    start, end, links = split_about(a["about.html"])
    new_start, new_end, new_links = split_about(b["about.html"])
    assert (start, end) == (new_start, new_end)
    assert new_links - links == {"/" + x:1 for x in NEW} and not links - new_links
    for route in LINKS:
        dst = next(x for x in NEW if x.startswith("fr/") == route.startswith("fr/"))
        assert b[route].count(f'href="/{dst}"'.encode()) == 1
        stripped, count = re.subn(rb'<p class="trip-option"><a href="/' + dst.encode() + rb'">[^<]+</a></p>', b"", b[route])
        assert count == 1 and stripped == a[route], route
        assert b[dst].count(f'href="/{route}"'.encode()) == 1
    print("187→189 canonicals; six exact reciprocal guide links; other public bytes unchanged.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
