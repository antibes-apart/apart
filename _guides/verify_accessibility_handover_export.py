"""Existing visitor decision owners only; no sitemap, planner or commercial changes."""
from pathlib import Path
import sys
from verify_travel_export import files,sitemap
from build import ORIGIN

PATHS={'fr/guides/cote-azur-sans-voiture-ter.html', 'fr/guides/antibes-sans-voiture.html', 'guides/antibes-without-car.html', 'guides/nice-airport-to-antibes-by-train.html', 'fr/guides/aeroport-nice-antibes-en-train.html', 'guides/french-riviera-without-car-ter.html'}

def verify(before,after):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    delta={key for key in a if a[key]!=b[key]}
    assert delta==PATHS,delta
    assert a["sitemap.xml"]==b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"]))==173
    for route in PATHS:
        assert ORIGIN+"/"+route in sitemap(b["sitemap.xml"])
        assert b[route].count(b'data-enquiry-surface="guide"')==a[route].count(b'data-enquiry-surface="guide"')==1
    print("Six existing accessibility handover routes only, 173 canonical sitemap and all other public bytes unchanged.")

if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
