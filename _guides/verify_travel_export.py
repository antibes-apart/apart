"""Verify the only public changes against the exact PR base."""
import argparse
from pathlib import Path
from xml.etree import ElementTree

from build import ORIGIN, site_manifest


def files(directory):
    return {file.relative_to(directory).as_posix(): file.read_bytes()
            for file in directory.rglob("*") if file.is_file()}


def sitemap(contents):
    urls = [entry.text for entry in ElementTree.fromstring(contents).findall(".//{*}loc")]
    assert len(urls) == len(set(urls)), "Duplicate sitemap URLs"
    return set(urls)


def verify(base, head):
    before, after = files(base), files(head)
    routes = {route for pair in site_manifest()["travel_release"]["routes"].values() for route in pair.values()}
    previous, candidate = (sitemap(site["sitemap.xml"]) for site in (before, after))
    origins = {ORIGIN + route: route for route in routes}
    delta = {origins[url] for url in candidate - previous}
    assert len(routes) == 42 and len(delta) == 4
    assert set(after) - set(before) == {route[1:] for route in delta}
    assert not set(before) - set(after)
    changed = {name for name in before if before[name] != after[name]}
    assert changed == {"about.html", "sitemap.xml"}, changed
    assert previous <= candidate and (len(previous), len(candidate)) == (97, 101)
    print(f"Verified {len(previous)} → {len(candidate)} unique sitemap URLs and four allowed files.")


if __name__ == "__main__":
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("base", type=Path)
    command.add_argument("head", type=Path)
    args = command.parse_args()
    verify(args.base, args.head)
