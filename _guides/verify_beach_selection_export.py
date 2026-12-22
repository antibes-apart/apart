"""Only eight existing bilingual owner pages may differ; no sitemap or commercial changes."""
from pathlib import Path
import sys
from verify_travel_export import files,sitemap

PATHS={
 "guides/antibes-sand-or-pebble-beaches.html","fr/guides/plages-antibes-sable-ou-galets.html",
 "guides/antibes-public-beach-facilities.html","fr/guides/plages-publiques-antibes-equipements.html",
 "guides/antibes-with-toddlers.html","fr/guides/antibes-avec-enfants-en-bas-age.html",
 "guides/antibes-base-beach-and-old-town.html","fr/guides/sejour-antibes-plage-et-vieille-ville.html",
}

def verify(before,after):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    changed={key for key in a if a[key]!=b[key]}
    assert changed==PATHS,changed
    assert a["sitemap.xml"]==b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"]))==163
    print("Eight existing pages, unchanged 163 canonical sitemap, all other public bytes unchanged.")

if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
