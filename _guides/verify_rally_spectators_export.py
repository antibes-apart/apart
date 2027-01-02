"""Prove only the two approved rally routes gained the dated visitor decision."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap
ROUTES={"guides/monte-carlo-rally.html","fr/guides/rallye-monte-carlo-depuis-antibes.html"}

def verify(before, after):
    a,b=files(Path(before)),files(Path(after))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==ROUTES
    assert a["sitemap.xml"]==b["sitemap.xml"]
    for route in ROUTES:
        stripped,count=re.subn(rb'<section class="rally-spectator-decision">.*?</section>',b"",b[route])
        assert count==1,route
        if route.startswith("fr/"):
            fresh="Les détails des cérémonies sont à revérifier dans le programme officiel."
            original="Dates à revérifier. Consultez le programme officiel pour savoir si une nouvelle édition a été annoncée."
        else:
            fresh="Individual ceremony details need rechecking in the official programme."
            original="Dates need to be rechecked. Use the official programme to check whether a new edition has been announced."
        assert stripped.count(fresh.encode())==1
        assert stripped.replace(fresh.encode(),original.encode(),1)==a[route],route
    print(f"{len(sitemap(a['sitemap.xml']))} byte-identical canonicals; exactly two dated rally spectator decisions; all other public bytes unchanged.")

if __name__=="__main__":
    verify(*sys.argv[1:])
