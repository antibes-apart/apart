"""Verify the precise bilingual beach guidance scope."""
from pathlib import Path
import sys
from verify_travel_export import files,sitemap
PATHS={"guides/antibes-sand-or-pebble-beaches.html","fr/guides/plages-antibes-sable-ou-galets.html"}

def verify(base,head):
    a,b=files(Path(base)),files(Path(head))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==PATHS
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    for route in PATHS:
        assert b[route].count(b"tres-belle-saison-pour-nos-eaux-de-baignade")==1
        assert b[route].count(b"des-eaux-de-baignade-de-grande-qualite")==1
    print("199 byte-identical canonicals; exactly two beach comparison pages changed; all other public bytes unchanged.")

if __name__=="__main__":
    verify(*sys.argv[1:])
