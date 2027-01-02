"""Exact six bilingual return-link corrections; every other public byte is preserved."""
from pathlib import Path
import sys
from verify_travel_export import files,sitemap
from test_winter_return_directions import ROUTES

a,b=map(lambda p:files(Path(p)),sys.argv[1:])
assert a.keys()==b.keys()
assert {k for k in a if a[k]!=b[k]}==set(ROUTES)
assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
for route,city in ROUTES.items():
    old=f'https://www.sncf-connect.com/train/horaires/antibes/{city}'.encode()
    new=f'https://www.sncf-connect.com/train/horaires/{city}/antibes'.encode()
    count=5 if city=="nice" else 2
    assert a[route].count(old)==count
    assert b[route]==a[route].replace(old,new)
print("Six exact return-link corrections; 199 canonicals and all other public bytes unchanged.")
