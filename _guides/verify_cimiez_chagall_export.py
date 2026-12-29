"""One independently dated museum decision in two existing localized guides."""
from pathlib import Path
import re,sys
from verify_travel_export import files,sitemap

ROUTES={"en":"guides/day-trip-nice-cimiez-museums-from-antibes.html",
        "fr":"fr/guides/excursion-musees-cimiez-nice-depuis-antibes.html"}
BLOCK=rb'<section><h2>(?:Matisse and Chagall: plan the museum stops in order|Matisse et Chagall : organiser les visites dans le bon ordre)</h2>.*?</section>'

def verify(before,after):
    a,b=files(Path(before)),files(Path(after))
    assert a.keys()==b.keys()
    assert {key for key in a if a[key]!=b[key]}==set(ROUTES.values())
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    for route in ROUTES.values():
        unchanged,n=re.subn(BLOCK,b"",b[route])
        assert n==1 and unchanged==a[route],route
    print("199 byte-identical sitemap canonicals; exactly two museum decision sections, all other public bytes unchanged.")
if __name__=="__main__": verify(*sys.argv[1:])
