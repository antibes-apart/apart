"""Exact public delta for the independent regional boat trip choice."""
from pathlib import Path
import re
import sys
from verify_travel_export import files, sitemap, split_about
from build import ORIGIN

NEW = set(['guides/french-riviera-boat-trips.html', 'fr/guides/excursions-bateau-cote-azur.html'])
LINKS = set(['guides/day-trip-lerins-from-antibes.html', 'fr/guides/excursion-iles-lerins-depuis-antibes.html', 'guides/day-trip-monaco-old-town-from-antibes.html', 'fr/guides/excursion-monaco-rocher-depuis-antibes.html', 'guides/day-trip-nice-old-town-from-antibes.html', 'fr/guides/excursion-vieux-nice-depuis-antibes.html', 'guides/day-trip-villefranche-sur-mer-from-antibes.html', 'fr/guides/excursion-villefranche-sur-mer-depuis-antibes.html'])

def verify(before, after):
    a, b = files(before), files(after)
    assert b.keys() - a.keys() == NEW and not a.keys() - b.keys()
    assert {key for key in a if a[key] != b[key]} == LINKS | {"about.html", "sitemap.xml"}
    old, new = sitemap(a["sitemap.xml"]), sitemap(b["sitemap.xml"])
    assert (len(old), len(new)) == (191, 193)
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
    print("191→193 canonicals; eight exact reciprocal guide links; other public bytes unchanged.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
