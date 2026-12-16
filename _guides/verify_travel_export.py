"""Verify the About discovery replacement against the exact PR base."""
import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

START = b"<!-- generated guides:start -->"
END = b"<!-- generated guides:end -->"


def files(directory):
    return {file.relative_to(directory).as_posix(): file.read_bytes()
            for file in directory.rglob("*") if file.is_file()}


def sitemap(contents):
    urls = [entry.text for entry in ElementTree.fromstring(contents).findall(".//{*}loc")]
    assert len(urls) == len(set(urls)), "Duplicate sitemap URLs"
    return set(urls)


class GuideLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = Counter()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href", "")
            if href.startswith(("/guides/", "/fr/guides/")):
                self.links[href] += 1


def split_about(document):
    assert document.count(START) == document.count(END) == 1
    before, _, remainder = document.partition(START)
    block, _, after = remainder.partition(END)
    parser = GuideLinks()
    parser.feed(block.decode())
    return before, after, parser.links


def verify(base, head):
    before, after = files(base), files(head)
    assert before.keys() == after.keys(), "Public files were added or removed"
    changed = {name for name in before if before[name] != after[name]}
    assert changed == {"about.html"}, changed
    a, b, old = split_about(before["about.html"])
    c, d, new = split_about(after["about.html"])
    assert (a, b) == (c, d), "Apartment copy, metadata, form entry or unrelated About content changed"
    assert old == new and len(new) == 108 and all(count == 1 for count in new.values()), (old - new, new - old)
    assert len(sitemap(after["sitemap.xml"])) == 115
    print("Verified 108 unchanged canonical guide hrefs, only About's generated navigation, and unchanged 115-URL sitemap.")


if __name__ == "__main__":
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("base", type=Path)
    command.add_argument("head", type=Path)
    args = command.parse_args()
    verify(args.base, args.head)
