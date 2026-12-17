"""Pin the exact newly admitted Monaco-Ville and Roquebrune day-trip decision routes."""
import argparse
from pathlib import Path

from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
PAIRS = (
    ('/guides/day-trip-monaco-old-town-from-antibes.html', '/fr/guides/excursion-monaco-rocher-depuis-antibes.html'),
    ('/guides/day-trip-roquebrune-castle-cap-moderne-from-antibes.html', '/fr/guides/excursion-roquebrune-chateau-cap-moderne-depuis-antibes.html'),
)


def verify(base, head):
    previous, current = files(base), files(head)
    expected = {path for pair in PAIRS for path in pair}
    assert current.keys() - previous.keys() == {path[1:] for path in expected}
    assert not previous.keys() - current.keys()
    assert {path for path in previous if previous[path] != current[path]} == {"about.html", "sitemap.xml"}
    before, after = sitemap(previous["sitemap.xml"]), sitemap(current["sitemap.xml"])
    assert (len(before), len(after)) == (125, 129)
    assert not before - after and after - before == {ORIGIN + path for path in expected}
    a, b, old = split_about(previous["about.html"])
    c, d, new = split_about(current["about.html"])
    assert (a, b) == (c, d) and not old - new and set(new - old) == expected
    assert (len(old), len(new)) == (118, 122) and all(count == 1 for count in new.values())

    for pair in PAIRS:
        for i, lang in enumerate(("en", "fr")):
            path = pair[i]
            html = current[path[1:]].decode()
            assert f'<link rel="canonical" href="{ORIGIN}{path}">' in html
            for other, url in zip(("en", "fr"), pair):
                assert f'hreflang="{other}" href="{ORIGIN}{url}"' in html
            query = "?lang=fr" if i else ""
            assert f'href="/contact.html{query}#enquiry"' in html
            assert 'noindex' not in html
    print("125→129 exact sitemap, 118→122 guide discovery, unchanged Home/Contact and all earlier guides.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("head", type=Path)
    args = parser.parse_args()
    verify(args.base, args.head)
