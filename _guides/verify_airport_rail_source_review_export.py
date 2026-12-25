"""Only the two localized airport pages may change; preserve all other public bytes."""
from pathlib import Path
import re,sys
from verify_travel_export import files,sitemap

PATHS={'guides/nice-airport-to-antibes-by-train.html','fr/guides/aeroport-nice-antibes-en-train.html'}
BLOCK=rb'{% if travel_day >= 20261225 and travel_day <= 20270112 %}<p>[^<]+A0[^<]+</p><p><small>[^<]+<time datetime="2027-01-12">(?:2027-01-12|12/01/2027)</time>[^<]+</small></p>{% else %}<p>[^<]+</p>{% endif %}<p><a href="https://www.nice.aeroport.fr/acces/trains">[^<]+</a></p>'

def verify(before,after):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    assert {key for key in a if a[key]!=b[key]}==PATHS
    assert a['sitemap.xml']==b['sitemap.xml'] and len(sitemap(a['sitemap.xml']))==197
    for route in PATHS:
        unchanged,n=re.subn(BLOCK,b'',b[route]);assert n==1 and unchanged==a[route],route
    print('197 unchanged sitemap canonicals; exactly two inserted dated airport rail claims, all other public bytes unchanged.')
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))
