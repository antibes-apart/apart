"""Only the existing transport pair gains one inserted, source-scoped section."""
from pathlib import Path
import sys
from verify_travel_export import files,sitemap
from build import ORIGIN

HEADINGS = {
    "guides/french-riviera-transport-pass.html": "Check tickets for each traveller and each boarding",
    "fr/guides/pass-transports-cote-azur.html": "Vérifier le titre de chaque voyageur et chaque montée",
}

def verify(before, after):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    delta={key for key in a if a[key]!=b[key]}
    assert delta==set(HEADINGS),delta
    assert a["sitemap.xml"]==b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"]))==191
    for route,title in HEADINGS.items():
        anchor=("<section><h2>"+title+"</h2>").encode()
        assert b[route].count(anchor)==1
        left,sep,rest=b[route].partition(anchor)
        section,close,right=rest.partition(b"</section>")
        assert sep and close
        assert left+right==a[route],route
        assert section.count(b"travel_day >= 20261224 and travel_day <= 20270112")==4
        assert b[route].count(b'data-enquiry-surface="guide"')==1
        assert ORIGIN+"/"+route in sitemap(b["sitemap.xml"])
    print("Two existing canonical transport guides only; 191 identical sitemap loc entries and unchanged other public bytes.")

if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
