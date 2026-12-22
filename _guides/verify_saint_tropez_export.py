"""One bilingual Saint-Tropez rail/bus/boat decision, eight precise existing guide links."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap,split_about
from build import ORIGIN

NEW={'guides/day-trip-saint-tropez-without-car-from-antibes.html', 'fr/guides/excursion-saint-tropez-sans-voiture-depuis-antibes.html'}
LINKS={'fr/guides/cote-azur-sans-voiture-ter.html', 'fr/guides/antibes-ou-cannes-ou-loger.html', 'fr/guides/excursion-cannes-suquet-vieux-port-depuis-antibes.html', 'guides/day-trip-frejus-roman-cloister-from-antibes.html', 'guides/day-trip-cannes-suquet-old-port-from-antibes.html', 'guides/french-riviera-without-car-ter.html', 'guides/antibes-vs-cannes-where-to-stay.html', 'fr/guides/excursion-frejus-arenes-cloitre-depuis-antibes.html'}

def verify(before,after):
    a,b=files(before),files(after)
    assert b.keys()-a.keys()==NEW and not a.keys()-b.keys()
    assert {key for key in a if a[key]!=b[key]}==LINKS|{"about.html","sitemap.xml"}
    old,new=sitemap(a["sitemap.xml"]),sitemap(b["sitemap.xml"])
    assert (len(old),len(new))==(183,185)
    assert new-old=={ORIGIN+"/"+x for x in NEW} and not old-new
    start,end,old_nav=split_about(a["about.html"])
    start2,end2,new_nav=split_about(b["about.html"])
    assert (start,end)==(start2,end2)
    assert new_nav-old_nav=={"/"+x:1 for x in NEW} and not old_nav-new_nav
    for route in LINKS:
        dst=next(x for x in NEW if x.startswith("fr/")==route.startswith("fr/"))
        assert b[route].count(f'href="/{dst}"'.encode())==1
        stripped,count=re.subn(rb'<p class="trip-option"><a href="/'+dst.encode()+rb'">[^<]+</a></p>',b"",b[route])
        assert count==1 and stripped==a[route],route
        assert b[dst].count(f'href="/{route}"'.encode())==1
    print("183→185 canonicals, 8 exact reciprocal guide links, About and sitemap only.")

if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
