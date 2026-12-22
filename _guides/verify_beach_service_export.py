"""Existing visitor decision owners only; no sitemap, planner or commercial changes."""
from pathlib import Path
import sys
from verify_travel_export import files,sitemap
from build import ORIGIN

PATHS={"fr/guides/antibes-ou-cannes-ou-loger.html","fr/guides/antibes-ou-juan-les-pins-ou-loger.html","fr/guides/antibes-ou-nice-ou-loger.html","guides/antibes-vs-cannes-where-to-stay.html","guides/antibes-vs-juan-les-pins-where-to-stay.html","guides/antibes-vs-nice-where-to-stay.html"}

def verify(before,after):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    delta={key for key in a if a[key]!=b[key]}
    assert delta==PATHS,delta
    assert a["sitemap.xml"]==b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"]))==185
    for route in PATHS:
        assert ORIGIN+"/"+route in sitemap(b["sitemap.xml"])
        assert b[route].count(b'data-enquiry-surface="guide"')==a[route].count(b'data-enquiry-surface="guide"')==1
    print("Six existing beach-service choice routes only, 185 canonical sitemap and all other public bytes unchanged.")

if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
