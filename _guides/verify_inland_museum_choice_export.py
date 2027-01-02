"""Exact existing inland rail museum-stop section delta."""
from pathlib import Path
import re,sys
from verify_travel_export import files,sitemap
from verify_inland_rail_export import NEW

BLOCK=r'<section><h2>(?:Breil or Tende: choose a museum stop that actually fits|Breil ou Tende : choisir une visite de musée adaptée)</h2>.*?</section>'.encode()

def verify(before,after):
    a,b=files(Path(before)),files(Path(after))
    assert a.keys()==b.keys()
    assert {key for key in a if a[key]!=b[key]}==NEW
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    for route in NEW:
        unchanged,n=re.subn(BLOCK,b"",b[route])
        assert n==1 and unchanged==a[route],route
    print("199 byte-identical sitemap canonicals; exactly two localized museum decision sections added, all other public bytes unchanged.")
if __name__=="__main__": verify(*sys.argv[1:])
