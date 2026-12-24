"""Exactly two existing itinerary routes; all other public bytes unchanged."""
from pathlib import Path
import sys
from verify_travel_export import files,sitemap
from build import ORIGIN
from test_cultural_calendar import PAGES

def verify(before,after):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    delta={key for key in a if a[key]!=b[key]}
    assert delta=={p[1:] for p in PAGES.values()},delta
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(b["sitemap.xml"]))==193
    for route in PAGES.values():
        assert ORIGIN+route in sitemap(b["sitemap.xml"])
        h=b[route[1:]]
        assert h.count(b'class="stay-day"')==a[route[1:]].count(b'class="stay-day"')==5
        assert h.count(b'data-enquiry-surface="guide"')==a[route[1:]].count(b'data-enquiry-surface="guide"')==1
    print("Two existing cultural itinerary routes only, 193 canonical sitemap and all other public bytes unchanged.")
if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
