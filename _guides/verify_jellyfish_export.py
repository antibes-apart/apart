"""Exact public delta: two dated paragraphs and sources per existing locale."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap
from test_jellyfish_notices import PATHS

BLOCK=rb'{% if travel_day >= 20261229 and travel_day <= 20270112 %}.*?{% endif %}<p><a href="[^"]+">[^<]+</a></p>'

def verify(base,head):
    a,b=files(Path(base)),files(Path(head))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==set(PATHS.values())
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    for route in PATHS.values():
        assert b[route].count(b"/les-actions-de-lutte")==1
        assert b[route].count(b"datePub=27%2F06%2F2024")==1
        stripped,count=re.subn(BLOCK,b"",b[route])
        assert count==2 and stripped==a[route],route
    print("199 byte-identical canonicals; exactly two dated sourced notice claims per existing bilingual owner; all other public bytes unchanged.")

if __name__=="__main__":
    verify(*sys.argv[1:])
