"""Only three existing bilingual event/planning canonical pairs may change."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

PATHS = {
    "guides/nice-carnival.html", "fr/guides/carnaval-nice-depuis-antibes.html",
    "guides/mandelieu-mimosa-festival.html", "fr/guides/fete-mimosa-mandelieu.html",
    "guides/antibes-in-april.html", "fr/guides/antibes-en-avril.html",
}


def verify(before, after):
    a, b = files(before), files(after)
    assert a.keys() == b.keys()
    delta = {key for key in a if a[key] != b[key]}
    assert delta == PATHS, delta
    assert a["sitemap.xml"] == b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"])) == 163
    print("Six existing routes enriched; unchanged 163-route sitemap and all other public bytes.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
