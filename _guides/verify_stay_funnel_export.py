"""Existing pages only: drop exactly the permitted presentation blocks to recover baseline bytes."""
import re
import sys
from pathlib import Path
from verify_travel_export import files, sitemap

DECISIONS={"guides/self-catering-holiday-antibes.html","fr/guides/sejour-autonome-cuisine-antibes.html",
           "guides/antibes-base-beach-and-old-town.html","fr/guides/sejour-antibes-plage-et-vieille-ville.html"}
MODULES={
 "guides/antibes-provencal-market.html","fr/guides/marche-provencal-antibes.html",
 "guides/antibes-public-beach-facilities.html","fr/guides/plages-publiques-antibes-equipements.html",
 "guides/antibes-without-car.html","fr/guides/antibes-sans-voiture.html",
 "guides/nice-airport-to-antibes-by-train.html","fr/guides/aeroport-nice-antibes-en-train.html",
}

def verify(base, head):
    a,b=files(Path(base)),files(Path(head))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==DECISIONS|MODULES
    for route in MODULES:
        strip=lambda body:re.subn(rb'<section class="stay-planning">.*?</section>',b"",body)
        x,n=strip(a[route]); y,m=strip(b[route])
        assert n==m==1 and x==y,route
    for route in DECISIONS:
        raw=b[route]
        raw,n=re.subn(rb'<nav class="stay-breadcrumb" aria-label="[^"]+">.*?</nav>',b"",raw)
        raw,m=re.subn(rb'<script type="application/ld\+json">[^<]*</script>',b"",raw)
        raw,k=re.subn(rb'<section class="stay-questions">.*?</section>',b"",raw)
        assert n==m==k==1 and raw==a[route],route
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==163
    assert a["about.html"]==b["about.html"]
    print("Exact public scope: 4 existing decision FAQs/breadcrumbs, 8 module refinements; sitemap/About/core byte-identical.")

if __name__=="__main__":
    verify(*sys.argv[1:])
