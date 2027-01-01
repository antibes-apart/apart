"""Verify the Jan 2 retirement is the only content change against the pinned base."""
import json
import re
import subprocess
import sys
from pathlib import Path

BASE = "e6ab12a4bcaf802b7bc524d2c52ff2c9c2407e75"
KEY = "new-year-2027-juan-access"
URL = "infos-pratiques-feu-dartifice-du-1er-janvier"
PAGES = ("guides/antibes-in-january.html", "fr/guides/antibes-en-janvier.html")
ALLOWED = {
    "_guides/travel-guides.json", *PAGES, "_guides/test_january_supplement.py",
    "_guides/verify_travel_pages.sh", "_guides/verify_january_expiry.py",
    ".github/workflows/apart-jan2-expiry.yml",
}


def original(path):
    return subprocess.check_output(["git", "show", f"{BASE}:{path}"]).decode()


def main():
    changed = set(subprocess.check_output(
        ["git", "diff", "--name-only", BASE, "HEAD"], text=True).splitlines())
    assert changed == ALLOWED, (changed, ALLOWED)
    source = original("_guides/travel-guides.json")
    expected = json.loads(source)
    del expected["sources"][KEY]
    claims = expected["guides"]["antibes-month-1"]["sections"][0]["claims"]
    assert sum(c.get("source") == KEY for c in claims) == 1
    claims[:] = [c for c in claims if c.get("source") != KEY]
    assert json.loads(Path("_guides/travel-guides.json").read_text()) == expected
    for page in PAGES:
        source = original(page)
        pattern = (r"{% if travel_day >= 20261216 and travel_day <= 20270101 %}"
                   r"[\s\S]*?{% else %}{% endif %}")
        matches = [m for m in re.finditer(pattern, source) if URL in m.group()]
        assert len(matches) == 1
        expected_page = source[:matches[0].start()] + source[matches[0].end():]
        assert Path(page).read_text() == expected_page
    print("Exact Jan 1 notice retirement and unrelated source parity verified.")


if __name__ == "__main__":
    main()
