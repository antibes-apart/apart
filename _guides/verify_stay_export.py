"""Audit exact public expansion, tools unchanged and 3-/5-day shape."""
import argparse
from pathlib import Path
from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
ROUTES = [
    (3, "/guides/three-day-car-free-antibes-itinerary.html", "/fr/guides/itineraire-3-jours-antibes-sans-voiture.html"),
    (5, "/guides/five-day-cultural-antibes-itinerary.html", "/fr/guides/itineraire-culturel-5-jours-antibes.html"),
]


def verify(base, head):
    previous, current = files(base), files(head)
    expected = {p for _, en, fr in ROUTES for p in (en, fr)}
    assert current.keys() - previous.keys() == {p[1:] for p in expected}
    assert not previous.keys() - current.keys()
    assert {p for p in previous if previous[p] != current[p]} == {"about.html", "sitemap.xml"}
    before, after = sitemap(previous["sitemap.xml"]), sitemap(current["sitemap.xml"])
    assert (len(before), len(after)) == (135, 139)
    assert not before - after and after - before == {ORIGIN + p for p in expected}
    a, b, old = split_about(previous["about.html"])
    c, d, new = split_about(current["about.html"])
    assert (a, b) == (c, d) and not old - new and set(new - old) == expected
    assert (len(old), len(new)) == (128, 132) and all(count == 1 for count in new.values())

    for days, en, fr in ROUTES:
        for i, lang in enumerate(("en", "fr")):
            path = (en,fr)[i]
            html = current[path[1:]].decode()
            assert f'<link rel="canonical" href="{ORIGIN}{path}">' in html
            assert 'noindex' not in html and f'<html lang="{lang}">' in html
            assert f'hreflang="en" href="{ORIGIN}{en}"' in html and f'hreflang="fr" href="{ORIGIN}{fr}"' in html
            assert f'href="/contact.html{"?lang=fr" if i else ""}#enquiry"' in html
            assert html.count('<section class="stay-day">') == days
            assert html.count('<section class="stay-tools">') == 1
    print("135→139 sitemap; 128→132 About; no changes to any other existing public file.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path); p.add_argument("head",type=Path)
    a = p.parse_args()
    verify(a.base, a.head)
