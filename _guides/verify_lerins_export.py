"""Compare git archive exports with the last accepted public site."""
from pathlib import Path
import sys

from build import site_manifest
from travel_guides import RELATED
from verify_travel_export import files, sitemap


def verify(before, after):
    base, candidate = files(before), files(after)
    owners = site_manifest()["travel_release"]["routes"]
    islands = {path[1:] for path in owners["lerins"].values()}
    entries = {path[1:] for path in owners["cannes-suquet-vieux-port"].values()}
    entries.update(path[1:] for path, _ in RELATED["rail"].values())
    assert base.keys() == candidate.keys()
    changed = {path for path in base if base[path] != candidate[path]}
    assert changed == islands | entries, changed
    for path in entries:
        assert candidate[path].count(b'<p class="trip-option">') == 1
        start = candidate[path].index(b'<p class="trip-option">')
        end = candidate[path].index(b'</p>', start) + len(b'</p>')
        assert candidate[path][:start] + candidate[path][end:] == base[path], path
    assert len(sitemap(candidate["sitemap.xml"])) == 163
    print("Two island guides, four localized links. All other public files byte-identical.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
