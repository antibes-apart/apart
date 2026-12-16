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
    assert before_urls == after_urls and len(after_urls) == 103
    assert set(before) == set(after)
    changed = {name for name in before if before[name] != after[name]}
    assert changed == {"guides/antibes-in-january.html", "fr/guides/antibes-en-janvier.html"}, changed
    print("Verified 103 unchanged sitemap URLs and only two allowed January page edits.")


if __name__ == "__main__":
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("base", type=Path)
    command.add_argument("head", type=Path)
    args = command.parse_args()
    verify(args.base, args.head)
