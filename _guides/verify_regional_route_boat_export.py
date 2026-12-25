"""Exact public delta for the existing regional-week and boat-choice owners."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap

WEEK={"en":"guides/seven-day-antibes-coast-markets-itinerary.html",
      "fr":"fr/guides/semaine-antibes-littoral-marches-itineraire.html"}
BOAT={"en":"guides/french-riviera-boat-trips.html",
      "fr":"fr/guides/excursions-bateau-cote-azur.html"}
PATHS=set(WEEK.values())|set(BOAT.values())

def verify(before,after):
    a,b=files(Path(before)),files(Path(after))
    assert a.keys()==b.keys()
    assert {k for k in a if a[k]!=b[k]}==PATHS
    assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==197
    print("197 byte-identical canonicals; exactly four existing bilingual regional-week/boat pages; all other public bytes unchanged.")

if __name__=="__main__":
    verify(*sys.argv[1:])
