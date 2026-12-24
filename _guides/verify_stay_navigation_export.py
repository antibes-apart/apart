"""Prove the six bilingual owners changed only their contextual stay selector."""
from pathlib import Path
import re,sys
from verify_travel_export import files,sitemap
from build import site_manifest

PATTERN=rb'<section class="stay-options">.*?</section>'
M=site_manifest()
CFG=M["stay_options"]
ROUTES={plan["id"]:{lang:page["route"][1:] for lang,page in plan["locales"].items()} for plan in M["stay_itineraries"]["plans"]}
ROUTES["antibes-rainy-day"]={lang:route[1:] for lang,route in M["travel_release"]["routes"]["antibes-rainy-day"].items()}
PATHS={path for owner in CFG["surfaces"] for path in ROUTES[owner].values()}

def verify(before,after):
    a,b=files(Path(before)),files(Path(after))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==PATHS
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==197
    for route in PATHS:
        old,n=re.subn(PATTERN,b"",a[route])
        new,m=re.subn(PATTERN,b"",b[route])
        assert n==(0 if route in ROUTES["four-day-family-car-free-stay"].values() else 1) and m==1
        assert old==new,route
    print("197 byte-identical sitemap canonicals; exactly twelve localized selectors, all other public bytes unchanged.")
if __name__=="__main__":
    verify(*sys.argv[1:])
