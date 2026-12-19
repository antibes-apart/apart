"""Audit exact additive beach blocks and unchanged protected static files."""
from collections import Counter
import re
import sys
from pathlib import Path
from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
NEW = {"guides/antibes-sand-or-pebble-beaches.html","fr/guides/plages-antibes-sable-ou-galets.html"}
MODULES = {
 "guides/antibes-public-beach-facilities.html","fr/guides/plages-publiques-antibes-equipements.html",
 "guides/antibes-with-toddlers.html","fr/guides/antibes-avec-enfants-en-bas-age.html",
 "guides/cap-antibes-coastal-path.html","fr/guides/cap-antibes-coastal-path.html",
 "guides/antibes-base-beach-and-old-town.html","fr/guides/sejour-antibes-plage-et-vieille-ville.html",
}

def verify(base, head):
    a,b=files(Path(base)),files(Path(head))
    assert b.keys()-a.keys()==NEW and not a.keys()-b.keys()
    assert {k for k in a if a[k]!=b[k]}=={"about.html","sitemap.xml"}|MODULES
    for route in MODULES:
        main,n=re.subn(rb'<section class="beach-planning">.*?</section>',b"",b[route])
        assert n==1 and main==a[route],route
    old,new=(sitemap(t["sitemap.xml"]) for t in (a,b))
    assert (len(old),len(new))==(155,157) and not old-new and new-old=={ORIGIN+"/"+x for x in NEW}
    lead,tail,old=split_about(a["about.html"]); new_lead,new_tail,new=split_about(b["about.html"])
    assert (lead,tail)==(new_lead,new_tail)
    assert (len(old),len(new))==(148,150) and old + Counter("/"+x for x in NEW)==new
    print("Exact public scope: +2 canonical URLs (155→157), eight additive beach blocks, About and sitemap only.")

if __name__=="__main__":
    verify(*sys.argv[1:])
