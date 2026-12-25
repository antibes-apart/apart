"""One reviewed ticket decision in the existing bilingual pair; protect all other bytes."""
from pathlib import Path
import re,sys
from verify_travel_export import files,sitemap
from verify_inland_rail_export import NEW

BLOCK=rb'<section><h2>(?:Tickets and fares: use the right operator|Billets et tarifs : choisir le bon exploitant)</h2>.*?</section>'

def verify(before,after):
    a,b=files(Path(before)),files(Path(after))
    assert a.keys()==b.keys()
    assert {key for key in a if a[key]!=b[key]}==NEW
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==197
    for route in NEW:
        unchanged,n=re.subn(BLOCK,b"",b[route])
        assert n==1 and unchanged==a[route],route
    print("197 byte-identical sitemap canonicals; exactly two ticket decision sections added, all other public bytes unchanged.")
if __name__=="__main__": verify(*sys.argv[1:])
