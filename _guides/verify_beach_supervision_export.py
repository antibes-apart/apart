"""Exact scope for dated named-beach supervision guidance."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap
PATHS={"guides/antibes-public-beach-facilities.html","fr/guides/plages-publiques-antibes-equipements.html"}
PREFIX=b"---\nlayout: null\n---\n{% assign travel_day = site.time | date: '%Y%m%d' | plus: 0 %}"

def verify(base,head):
    a,b=files(Path(base)),files(Path(head))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==PATHS
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==197
    for route in PATHS:
        assert b[route].startswith(PREFIX)
        stripped,count=re.subn(rb'<div class="beach-supervision">.*?</div>',b"",b[route][len(PREFIX):])
        assert count==1 and stripped==a[route],route
    print("197 byte-identical canonicals; exactly two dated supervision modules; all other public bytes unchanged.")

if __name__=="__main__":
    verify(*sys.argv[1:])
