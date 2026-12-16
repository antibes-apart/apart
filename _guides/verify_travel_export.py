"""Verify the only public changes against the exact PR base."""
import argparse
from pathlib import Path
from xml.etree import ElementTree



def files(directory):
    return {file.relative_to(directory).as_posix(): file.read_bytes()
            for file in directory.rglob("*") if file.is_file()}


def sitemap(contents):
    urls = [entry.text for entry in ElementTree.fromstring(contents).findall(".//{*}loc")]
    assert len(urls) == len(set(urls)), "Duplicate sitemap URLs"
    return set(urls)


def verify(base, head):
    before, after = files(base), files(head)
    before_urls, after_urls = (sitemap(site["sitemap.xml"]) for site in (before, after))
    routes = {"guides/maurice-rouvier-promenade-from-antibes.html", "fr/guides/promenade-maurice-rouvier-depuis-antibes.html"}
    assert before_urls <= after_urls and (len(before_urls), len(after_urls)) == (113, 115)
    assert after_urls - before_urls == {"https://www.apartantibes.com/" + route for route in routes}
    assert set(after) - set(before) == routes and not set(before) - set(after)
    changed = {name for name in before if before[name] != after[name]}
    assert changed == {"about.html", "sitemap.xml"}, changed
    print("Verified 113 → 115 sitemap URLs and two new Maurice Rouvier promenade pages.")


if __name__ == "__main__":
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("base", type=Path)
    command.add_argument("head", type=Path)
    args = command.parse_args()
    verify(args.base, args.head)
