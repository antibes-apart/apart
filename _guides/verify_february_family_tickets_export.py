"""Exact existing February family-ticket section delta."""
from pathlib import Path
import re,sys
from verify_travel_export import files,sitemap
NEW={"guides/antibes-in-february.html","fr/guides/antibes-en-fevrier.html"}
BLOCK=r'<section><h2>(?:With children: compare seating, standing and exhibition tickets|Avec des enfants : comparer tribune, promenoir et exposition)</h2>.*?</section>'.encode()
def verify(before,after):
    a,b=files(Path(before)),files(Path(after))
    assert a.keys()==b.keys()
    assert {key for key in a if a[key]!=b[key]}==NEW
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    for route in NEW:
        unchanged,n=re.subn(BLOCK,b"",b[route])
        assert n==1 and unchanged==a[route],route
    print("199 byte-identical sitemap canonicals; exactly two localized February family-ticket sections added, all other public bytes unchanged.")
if __name__=="__main__": verify(*sys.argv[1:])
