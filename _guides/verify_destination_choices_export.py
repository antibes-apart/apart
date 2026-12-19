"""Audit exact additive destination blocks and unchanged protected static files."""
from collections import Counter
import re
import sys
from pathlib import Path
from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
NEW = {"guides/cap-dramont-from-antibes.html","fr/guides/excursion-cap-dramont-depuis-antibes.html",
       "guides/valbonne-village-from-antibes.html","fr/guides/excursion-village-valbonne-depuis-antibes.html"}
MODULES = {
 "guides/day-trip-frejus-roman-cloister-from-antibes.html","fr/guides/excursion-frejus-arenes-cloitre-depuis-antibes.html",
 "guides/antibes-provencal-market.html","fr/guides/marche-provencal-antibes.html",
 "guides/day-trip-menton-garavan-gardens-from-antibes.html","fr/guides/excursion-jardins-menton-garavan-depuis-antibes.html",
 "guides/day-trip-riviera-villas-from-antibes.html","fr/guides/excursion-villas-kerylos-ephrussi-depuis-antibes.html",
 "guides/art-design-day-trips-from-antibes.html","fr/guides/excursions-art-design-depuis-antibes.html",
}

def verify(base, head):
    a,b=files(Path(base)),files(Path(head))
    assert b.keys()-a.keys()==NEW and not a.keys()-b.keys()
    assert {k for k in a if a[k]!=b[k]}=={"about.html","sitemap.xml"}|MODULES
    for route in MODULES:
        main,n=re.subn(rb'<section class="destination-planning">.*?</section>',b"",b[route])
        assert n==1 and main==a[route],route
    old,new=(sitemap(t["sitemap.xml"]) for t in (a,b))
    assert (len(old),len(new))==(157,161) and not old-new and new-old=={ORIGIN+"/"+x for x in NEW}
    lead,tail,old=split_about(a["about.html"]); new_lead,new_tail,new=split_about(b["about.html"])
    assert (lead,tail)==(new_lead,new_tail)
    assert (len(old),len(new))==(150,154) and old + Counter("/"+x for x in NEW)==new
    print("Exact public scope: +4 canonical URLs (157→161), ten additive destination blocks, About and sitemap only.")

if __name__=="__main__":
    verify(*sys.argv[1:])
