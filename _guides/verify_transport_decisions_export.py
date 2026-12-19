"""Audit exact public expansion, no protected file edits, only additive modules."""
from collections import Counter
import re
import sys
from pathlib import Path

from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
NEW = {"guides/antibes-car-or-public-transport.html", "fr/guides/antibes-voiture-ou-transports.html"}
MODULES = {
 "guides/nice-airport-to-antibes-by-train.html", "fr/guides/aeroport-nice-antibes-en-train.html",
 "guides/french-riviera-without-car-ter.html", "fr/guides/cote-azur-sans-voiture-ter.html",
 "guides/day-trip-biot-from-antibes.html", "fr/guides/excursion-biot-depuis-antibes.html",
}


def verify(base, head):
    a,b = files(Path(base)),files(Path(head))
    assert b.keys()-a.keys()==NEW and not a.keys()-b.keys()
    assert {k for k in a if a[k]!=b[k]}=={"about.html","sitemap.xml"}|MODULES
    for route in MODULES:
        main,n = re.subn(rb'<section class="transport-resolution">.*?</section>',b"",b[route])
        assert n==1 and main==a[route],route
    old,new = (sitemap(t["sitemap.xml"]) for t in (a,b))
    assert (len(old),len(new))==(145,147) and not old-new and new-old=={ORIGIN+"/"+x for x in NEW}
    lead,tail,old = split_about(a["about.html"])
    new_lead,new_tail,new = split_about(b["about.html"])
    assert (lead,tail)==(new_lead,new_tail)
    assert (len(old),len(new))==(138,140) and old + Counter("/"+x for x in NEW)==new
    print("Exact public scope: +2 canonical URLs (145→147), six additive modules, About and sitemap only.")


if __name__ == "__main__":
    verify(*sys.argv[1:])
