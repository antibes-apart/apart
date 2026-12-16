"""Guard the exact public delta and pin the localized starter links."""
import argparse
from pathlib import Path

from verify_travel_export import files, sitemap

START = b"            <!-- stay-planning:start -->\n"
END = b"            <!-- stay-planning:end -->\n"
CHOICES = {
    "en": ("/guides/nice-airport-to-antibes-by-train.html", "/guides/antibes-without-car.html", "/guides/antibes-public-beach-facilities.html", "/about.html#guides-en"),
    "fr": ("/fr/guides/aeroport-nice-antibes-en-train.html", "/fr/guides/antibes-sans-voiture.html", "/fr/guides/plages-publiques-antibes-equipements.html", "/about.html#guides-fr"),
}
ORIGIN = "https://www.apartantibes.com"


def verify(base, head):
    before, after = files(base), files(head)
    assert before.keys() == after.keys(), "Public files were added or removed"
    changed = {path for path in before if before[path] != after[path]}
    assert changed == {"index.html"}, changed
    current = after["index.html"]
    assert current.count(START) == current.count(END) == 1
    begin, _, rest = current.partition(START)
    block, _, end = rest.partition(END)
    assert begin + end == before["index.html"], "Unrelated homepage content changed"
    assert begin.endswith(b'train station (10 min), bus station in front of the building.</p>\n')
    assert end.lstrip().startswith(b"</section>")
    urls = sitemap(after["sitemap.xml"])
    assert len(urls) == 115
    for locale, destinations in CHOICES.items():
        assert block.count(f'<details lang="{locale}"'.encode()) == 1
        for href in destinations:
            assert block.count(f'href="{href}"'.encode()) == 1
            url, _, anchor = href.partition("#")
            assert ORIGIN + url in urls
            target = after[url[1:]]
            if anchor:
                assert f'id="{anchor}"'.encode() in target
            else:
                assert f'<link rel="canonical" href="{ORIGIN}{url}"'.encode() in target
        print(f"{locale}: three existing canonical guides and one working About language anchor.")
    assert block.count(b'href="') == 8
    print("Only the Home Location insert changed; 115 sitemap URLs, guide discovery, tools and enquiry preserved.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("head", type=Path)
    args = parser.parse_args()
    verify(args.base, args.head)
