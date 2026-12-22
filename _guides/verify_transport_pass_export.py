"""One bilingual travel-pass owner and six link surfaces; preserve all other public bytes."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap, split_about
from build import ORIGIN

NEW = {"guides/french-riviera-transport-pass.html", "fr/guides/pass-transports-cote-azur.html"}
LINKS = {
    "guides/antibes-without-car.html", "fr/guides/antibes-sans-voiture.html",
    "guides/french-riviera-without-car-ter.html", "fr/guides/cote-azur-sans-voiture-ter.html",
    "guides/nice-airport-to-antibes-by-train.html", "fr/guides/aeroport-nice-antibes-en-train.html",
}

def verify(before, after):
    a, b = files(before), files(after)
    assert b.keys() - a.keys() == NEW and not (a.keys() - b.keys())
    delta = {key for key in a if a[key] != b[key]}
    assert delta == LINKS | {"about.html", "sitemap.xml"}, delta
    old, new = sitemap(a["sitemap.xml"]), sitemap(b["sitemap.xml"])
    assert len(old) == 163 and len(new) == 165
    assert new - old == {ORIGIN + "/" + path for path in NEW} and not old - new
    before, aft, old_nav = split_about(a["about.html"])
    before2, aft2, new_nav = split_about(b["about.html"])
    assert (before,aft) == (before2,aft2)
    assert new_nav - old_nav == {"/" + path: 1 for path in NEW} and not old_nav - new_nav
    for route in LINKS:
        dst = "fr/guides/pass-transports-cote-azur.html" if route.startswith("fr/") else "guides/french-riviera-transport-pass.html"
        assert b[route].count(f'href="/{dst}"'.encode()) == 1
        import re
        stripped, count = re.subn(rb'<p class="trip-option"><a href="/' + dst.encode() + rb'">[^<]+</a></p>', b"", b[route])
        assert count == 1 and stripped == a[route], route
    print("165-route sitemap (+2), six precise contextual links and About navigation; no other public modifications.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
