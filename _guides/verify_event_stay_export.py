"""Audit exact additive season planning blocks and unchanged protected static files."""
from collections import Counter
import re
import sys
from pathlib import Path
from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
NEW = {"guides/cannes-games-festival-from-antibes.html","fr/guides/festival-des-jeux-cannes-depuis-antibes.html",
       "guides/canneseries-screening-from-antibes.html","fr/guides/canneseries-projection-depuis-antibes.html"}
MODULES = {
 "guides/mipim-cannes-from-antibes.html","fr/guides/mipim-cannes-depuis-antibes.html",
 "guides/cannes-lions-from-antibes.html","fr/guides/cannes-lions-depuis-antibes.html",
 "guides/jazz-a-juan-visit.html","fr/guides/jazz-a-juan-depuis-antibes.html",
 "guides/voiles-antibes-visit.html","fr/guides/voiles-antibes-depuis-antibes.html",
}

def verify(base, head):
    a,b=files(Path(base)),files(Path(head))
    assert b.keys()-a.keys()==NEW and not a.keys()-b.keys()
    assert {k for k in a if a[k]!=b[k]}=={"about.html","sitemap.xml"}|MODULES
    for route in MODULES:
        main,n=re.subn(rb'<section class="event-stay-planning">.*?</section>',b"",b[route])
        assert n==1 and main==a[route],route
    old,new=(sitemap(t["sitemap.xml"]) for t in (a,b))
    assert (len(old),len(new))==(151,155) and not old-new and new-old=={ORIGIN+"/"+x for x in NEW}
    lead,tail,old=split_about(a["about.html"]); new_lead,new_tail,new=split_about(b["about.html"])
    assert (lead,tail)==(new_lead,new_tail)
    assert (len(old),len(new))==(144,148) and old + Counter("/"+x for x in NEW)==new
    print("Exact public scope: +4 canonical URLs (151→155), eight additive event blocks, About and sitemap only.")

if __name__=="__main__":
    verify(*sys.argv[1:])
