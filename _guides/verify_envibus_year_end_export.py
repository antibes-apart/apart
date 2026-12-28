"""Verify the exact bilingual scope and preserve all other public bytes."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap
PATHS={"guides/french-riviera-transport-pass.html","fr/guides/pass-transports-cote-azur.html"}
BLOCK=rb'{% if travel_day >= 20261228 and travel_day <= 20270104 %}.*?{% else %}{% endif %}'
def verify(base,head):
    a,b=files(Path(base)),files(Path(head))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==PATHS
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    for route in PATHS:
        assert b[route].count(b"ventes-en-agences-commerciales-et-dat-impossibles-du-31-12-au-04-01")==1
        assert b[route].count(b"acheter-mon-titre-en-ligne")==1
        normalized,count=re.subn(BLOCK,b"",b[route])
        assert count==2 and normalized==a[route],route
    print("199 byte-identical canonicals; exactly two inserted dated claims in the existing bilingual guides; all other bytes unchanged.")
if __name__=="__main__":
    verify(*sys.argv[1:])
