"""Exact public delta: six localized pages, two independently withdrawing claims."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap
ROUTES={
    "guides/antibes-rainy-day.html","fr/guides/antibes-quand-il-pleut.html",
    "guides/picasso-museum-antibes.html","fr/guides/picasso-museum-antibes.html",
    "guides/fort-carre-antibes.html","fr/guides/fort-carre-antibes.html",
}
def verify(base,head):
    a,b=files(Path(base)),files(Path(head))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==ROUTES
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    for route in ROUTES:
        stripped,n=re.subn(rb'{% if travel_day >= 20261229 and travel_day <= (?:20261231|20270101) %}.*?{% else %}{% endif %}',b"",b[route],flags=re.S)
        assert n==2 and stripped==a[route],route
    print("199 byte-identical sitemap canonicals; exactly six existing guide pages and independently expiring closure notices; all other public bytes unchanged.")
if __name__=="__main__":
    verify(*sys.argv[1:])
