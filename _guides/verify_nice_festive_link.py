"""Exact public-byte and expiry checks for the Nice festive source repair."""
from pathlib import Path
import sys

from verify_travel_export import files

OLD = b"https://www.lignesdazur.com/uploads/plan_autour_du_tram_1_09_2025_web_ca8437fca7.pdf"
NEW = b"https://autourdemoi.lignesdazur.com/fr/schedules/line/L1"
NICE = {"guides/nice-christmas-market.html", "fr/guides/marche-noel-nice-depuis-antibes.html"}


def exact(base, head):
    previous, current = files(base), files(head)
    assert previous.keys() == current.keys()
    assert {path for path in previous if previous[path] != current[path]} == NICE
    for path in NICE:
        assert OLD in previous[path] and current[path] == previous[path].replace(OLD, NEW)


def rendered(fresh, stale):
    for path in NICE:
        first, second = ((directory / path).read_bytes() for directory in (fresh, stale))
        assert all(OLD not in page and page.count(NEW) == 1 for page in (first, second))
        assert b'datetime="2027-01-03"' in first and b'datetime="2027-01-03"' not in second
        assert b'datetime="2026-12-22"' in first and b'datetime="2026-12-22"' not in second
        for page in (first, second):
            assert f'href="https://www.apartantibes.com/{path}"'.encode() in page
            query = "?lang=fr" if path.startswith("fr/") else ""
            assert f'href="/contact.html{query}#enquiry"'.encode() in page


if __name__ == "__main__":
    base, head, fresh, stale = map(Path, sys.argv[1:])
    exact(base, head)
    rendered(fresh, stale)
    print("Only the Nice EN/FR source URL changed; inclusive Dec22/Dec23 fallback and inquiry verified.")
