"""Only two existing bilingual lodging comparison owners may change."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

PATHS = {
    "guides/antibes-vs-cannes-where-to-stay.html", "fr/guides/antibes-ou-cannes-ou-loger.html",
    "guides/antibes-vs-nice-where-to-stay.html", "fr/guides/antibes-ou-nice-ou-loger.html",
}


def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"])) == 163
    print("Four existing regional-base pages, unchanged 163-route sitemap and all other public bytes.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
