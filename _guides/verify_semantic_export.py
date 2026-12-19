"""Pin exact AA-A public expansion and the only legal contextual insertions."""
import argparse
from pathlib import Path
import re

from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
HUB = ("/guides/art-design-day-trips-from-antibes.html", "/fr/guides/excursions-art-design-depuis-antibes.html")
SCOPED = {
    "fr/guides/antibes-ou-monaco-ou-loger.html",
    "fr/guides/excursion-biot-depuis-antibes.html",
    "fr/guides/excursion-cannes-suquet-vieux-port-depuis-antibes.html",
    "fr/guides/excursion-mougins-musees-depuis-antibes.html",
    "fr/guides/excursion-vence-matisse-depuis-antibes.html",
    "guides/antibes-vs-monaco-where-to-stay.html",
    "guides/day-trip-biot-from-antibes.html",
    "guides/day-trip-cannes-suquet-old-port-from-antibes.html",
    "guides/day-trip-mougins-art-museums-from-antibes.html",
    "guides/day-trip-vence-matisse-from-antibes.html",
}


def verify(base, head):
    previous, current = files(base), files(head)
    assert current.keys() - previous.keys() == {path[1:] for path in HUB}
    assert not previous.keys() - current.keys()
    assert {path for path in previous if previous[path] != current[path]} == SCOPED | {"about.html", "sitemap.xml"}
    before, after = sitemap(previous["sitemap.xml"]), sitemap(current["sitemap.xml"])
    assert (len(before), len(after)) == (133, 135) and not before - after and after - before == {ORIGIN + path for path in HUB}
    a, b, old = split_about(previous["about.html"])
    c, d, new = split_about(current["about.html"])
    assert (a, b) == (c, d) and not old - new and set(new - old) == set(HUB)
    assert (len(old), len(new)) == (126, 128) and all(count == 1 for count in new.values())
    for name in SCOPED:
        retained, removed = re.subn(rb'<section class="semantic-next">.*?</section>', b"", current[name], flags=re.S)
        assert removed == 1 and retained == previous[name], name
    for i, lang in enumerate(("en", "fr")):
        path = HUB[i]
        html = current[path[1:]].decode()
        assert f'<link rel="canonical" href="{ORIGIN}{path}">' in html
        assert 'noindex' not in html and f'<html lang="{lang}">' in html
        for other, url in zip(("en", "fr"), HUB):
            assert f'hreflang="{other}" href="{ORIGIN}{url}"' in html
        assert f'href="/contact.html{"?lang=fr" if i else ""}#enquiry"' in html
        assert html.count('<ul class="comparison-cards">') == 1 and html.count("<li><h3>") == 6
    print("133→135 sitemap; 126→128 About; exact 10 existing pages differ solely by a contextual block.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("head", type=Path)
    args = p.parse_args()
    verify(args.base, args.head)
