"""Check the only permitted exported changes against the pre-release site."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree

from build import ORIGIN


def files(root):
    return {str(path.relative_to(root)): path for path in root.rglob("*") if path.is_file()}


def sitemap(root):
    urls = ElementTree.parse(root / "sitemap.xml").findall("{*}url/{*}loc")
    locations = [url.text for url in urls]
    assert len(locations) == len(set(locations)), "Duplicate sitemap URLs"
    return set(locations)


def verify(base, release):
    approved = json.loads(Path(__file__).with_name("festive-release.json").read_text())["routes"]
    paths = {path for locales in approved.values() for path in locales.values()}
    original, current = files(base), files(release)
    assert current.keys() - original.keys() == {path.lstrip("/") for path in paths}
    assert not original.keys() - current.keys()
    changed = {path for path in original if original[path].read_bytes() != current[path].read_bytes()}
    assert changed == {"about.html", "sitemap.xml"}, changed
    old_urls, urls = sitemap(base), sitemap(release)
    assert len(old_urls) == 15 and len(urls) == 25
    assert urls - old_urls == {ORIGIN + path for path in paths}
    assert not old_urls - urls


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    verify(args.base, args.release)
