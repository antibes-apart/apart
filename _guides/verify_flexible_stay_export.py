"""Audit exact additive selector blocks and unchanged protected static files."""
from collections import Counter
import re
import sys
from pathlib import Path
from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
NEW = {"guides/weekend-in-antibes-late-arrival.html", "fr/guides/week-end-antibes-arrivee-tardive.html",
       "guides/seven-day-antibes-coast-markets-itinerary.html", "fr/guides/semaine-antibes-littoral-marches-itineraire.html"}
MODULES = {
 "guides/three-day-car-free-antibes-itinerary.html","fr/guides/itineraire-3-jours-antibes-sans-voiture.html",
 "guides/five-day-cultural-antibes-itinerary.html","fr/guides/itineraire-culturel-5-jours-antibes.html",
 "guides/antibes-rainy-day.html","fr/guides/antibes-quand-il-pleut.html",
}

def verify(base, head):
    a,b=files(Path(base)),files(Path(head))
    assert b.keys()-a.keys()==NEW and not a.keys()-b.keys()
    assert {k for k in a if a[k]!=b[k]}=={"about.html","sitemap.xml"}|MODULES
    for route in MODULES:
        main,n=re.subn(rb'<section class="stay-options">.*?</section>',b"",b[route])
        assert n==1 and main==a[route],route
    old,new=(sitemap(t["sitemap.xml"]) for t in (a,b))
    assert (len(old),len(new))==(147,151) and not old-new and new-old=={ORIGIN+"/"+x for x in NEW}
    lead,tail,old=split_about(a["about.html"]); new_lead,new_tail,new=split_about(b["about.html"])
    assert (lead,tail)==(new_lead,new_tail)
    assert (len(old),len(new))==(140,144) and old + Counter("/"+x for x in NEW)==new
    print("Exact public scope: +4 canonical URLs (147→151), six additive selector blocks, About and sitemap only.")

if __name__=="__main__":
    verify(*sys.argv[1:])
