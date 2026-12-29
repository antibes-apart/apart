"""Confirm the existing Vence pair alone changes; all canonical and commerce bytes unchanged."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

PATHS={"guides/day-trip-vence-matisse-from-antibes.html","fr/guides/excursion-vence-matisse-depuis-antibes.html"}

def verify(before, after):
    a,b=files(Path(before)),files(Path(after))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==PATHS
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
    print("199 byte-identical canonicals; exactly two existing Vence pages changed.")

if __name__=="__main__":
    verify(*sys.argv[1:])
