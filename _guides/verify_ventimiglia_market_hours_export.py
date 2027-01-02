"""Verify only the existing localized Ventimiglia market decision section is added."""
from pathlib import Path
import re,sys
from verify_travel_export import files,sitemap
from verify_ventimiglia_export import NEW

# Keep a bytes regex compatible with the accented French heading.
BLOCK='<section><h2>(?:Market hours, location and parking|Horaires, emplacement et stationnement du marché)</h2>.*?</section>'.encode()
URLS=('modifica-agli-orari-del-mercato-del-venerdi','allegato-1-nuovo-regolamento-aree-pubbliche','ordinanza-n-59-391450')

def verify(before,after):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    assert {key for key in a if a[key]!=b[key]}==NEW
    assert a['sitemap.xml']==b['sitemap.xml'] and len(sitemap(a['sitemap.xml']))==199
    for route in NEW:
        blocks=re.findall(BLOCK,b[route]);assert len(blocks)==1,route
        assert blocks[0].count(b'{% if travel_day >= 20261229 and travel_day <= 20270112 %}')==3
        assert all(url.encode() in blocks[0] for url in URLS)
        unchanged,n=re.subn(BLOCK,b'',b[route]);assert n==1 and unchanged==a[route],route
    print('199 unchanged sitemap canonicals; exactly two inserted dated market decision sections, all other public bytes unchanged.')
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))
