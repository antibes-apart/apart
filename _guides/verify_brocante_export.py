"""Exact two-page public delta; existing canonical links and public bytes preserved."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap
from test_brocante_relocation import ROUTES,TITLES

def verify(base,head):
    a,b=files(Path(base)),files(Path(head))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}=={p.lstrip("/") for p in ROUTES.values()}
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    for lang,route in ROUTES.items():
        route=route.lstrip("/")
        pattern=rb'<section><h2>'+re.escape(TITLES[lang].encode())+rb'</h2>.*?</section>'
        normalized,n=re.subn(pattern,b"",b[route])
        assert n==1 and normalized==a[route],route
    print("199 byte-identical canonicals; exactly one sourced market section on each existing locale; all other public bytes unchanged.")
if __name__=="__main__":
    verify(*sys.argv[1:])
