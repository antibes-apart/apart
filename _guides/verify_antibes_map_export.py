"""Exact public delta for Antibes local map/orientation and donor journeys."""
from pathlib import Path
import re
import sys
from verify_travel_export import files, sitemap, split_about
from build import ORIGIN

NEW = {"guides/antibes-map.html", "fr/guides/carte-antibes.html"}
LINKS = {"guides/antibes-without-car.html", "fr/guides/antibes-sans-voiture.html",
         "guides/antibes-provencal-market.html", "fr/guides/marche-provencal-antibes.html",
         "guides/fort-carre-antibes.html", "fr/guides/fort-carre-antibes.html",
         "guides/cap-antibes-coastal-path.html", "fr/guides/cap-antibes-coastal-path.html"}

def verify(before, after):
    a,b=files(Path(before)),files(Path(after))
    assert b.keys()-a.keys()==NEW and not a.keys()-b.keys()
    assert {k for k in a if a[k]!=b[k]}==LINKS | {"about.html","sitemap.xml"}
    old,new=sitemap(a["sitemap.xml"]),sitemap(b["sitemap.xml"])
    assert (len(old),len(new))==(197,199)
    assert new-old=={ORIGIN+"/"+x for x in NEW} and not old-new
    start,end,links=split_about(a["about.html"])
    new_start,new_end,new_links=split_about(b["about.html"])
    assert (start,end)==(new_start,new_end)
    assert new_links-links=={"/"+x:1 for x in NEW} and not links-new_links
    for route in LINKS:
        dst=next(x for x in NEW if x.startswith("fr/")==route.startswith("fr/"))
        assert b[route].count(f'href="/{dst}"'.encode())==1
        stripped,n=re.subn(rb'<p class="trip-option"><a href="/'+dst.encode()+rb'">[^<]+</a></p>', b"", b[route])
        assert n==1 and stripped==a[route],route
        assert b[dst].count(f'href="/{route}"'.encode())==1
    print("197→199 canonicals; eight exact reciprocal guide links; other public bytes unchanged.")

if __name__=="__main__":
    verify(*sys.argv[1:])
