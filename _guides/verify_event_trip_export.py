"""Only two existing bilingual event visit owners may change."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

PATHS = {
    "guides/jazz-a-juan-visit.html", "fr/guides/jazz-a-juan-depuis-antibes.html",
    "guides/monte-carlo-masters-from-antibes.html", "fr/guides/monte-carlo-masters-depuis-antibes.html",
}


def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"])) == 163
    print("Four existing event trip pages, unchanged 163-route sitemap and all other public bytes.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
