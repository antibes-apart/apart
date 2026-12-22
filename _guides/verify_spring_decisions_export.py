"""Only two existing bilingual season/event owners may change."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

PATHS = {
    "guides/grasse-expo-rose-visit.html", "fr/guides/grasse-expo-rose-depuis-antibes.html",
    "guides/when-to-stay-in-antibes-by-interest.html", "fr/guides/quand-sejourner-antibes-selon-vos-envies.html",
}


def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"])) == 163
    print("Four existing spring decision/event pages, unchanged 163-route sitemap and all other public bytes.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
