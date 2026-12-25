"""Exact public delta for the existing bilingual rainy/free guide owners."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap

ROUTES={
    "guides/antibes-rainy-day.html": "A quiet reading break in central Antibes",
    "fr/guides/antibes-quand-il-pleut.html": "Une pause lecture tranquille dans le centre",
    "guides/free-things-to-do-antibes.html": "An indoor reading option",
    "fr/guides/activites-gratuites-antibes.html": "Une option de lecture à l’abri",
}
RESTORE={
    "guides/antibes-rainy-day.html":("If none of these places suits your day","If neither place suits your day"),
    "guides/free-things-to-do-antibes.html":("in the no-admission plan.</p>","in the no-admission plan. There is no verified free indoor stop in this itinerary.</p>"),
    "fr/guides/activites-gratuites-antibes.html":("dans ce parcours sans billet.</p>","dans ce parcours sans billet. Cet itinéraire ne propose pas de lieu intérieur dont la gratuité ait été vérifiée.</p>"),
}
def verify(base,head):
    a,b=files(Path(base)),files(Path(head))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==set(ROUTES)
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==197
    for route,title in ROUTES.items():
        pattern=rb'<section><h2>'+re.escape(title.encode())+rb'</h2>.*?</section>'
        stripped,count=re.subn(pattern,b"",b[route],flags=re.S)
        assert count==1,route
        if route in RESTORE:
            new,old=(v.encode() for v in RESTORE[route])
            assert stripped.count(new)==1
            stripped=stripped.replace(new,old)
        assert stripped==a[route],route
    print("197 byte-identical sitemap canonicals; exactly four existing guide pages and scoped library sections/caveats; all other public bytes unchanged.")
if __name__=="__main__":
    verify(*sys.argv[1:])
