"""Verify the scope without changing the existing canonical inventory."""
import sys
import re
from pathlib import Path
from verify_travel_export import files,sitemap
from test_beach_order import CONFIG

base,head=map(Path,sys.argv[1:])
a,b=({k:v for k,v in files(root).items() if not k.startswith("_checks/")} for root in (base,head))
assert a.keys()==b.keys()
assert {k for k in a if a[k]!=b[k]}==set(CONFIG["paths"])
assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
for route in CONFIG["paths"]:
    pattern=rb'{% if travel_day >= 20261229 and travel_day <= 20270112 %}.*?{% endif %}<p><a href="[^"]+">[^<]+</a></p>'
    removed=[]
    def select(m):
        block=m.group(0)
        if any(order.encode() in block for order in CONFIG["ids"]):
            removed.append(block)
            return b""
        return block
    assert re.sub(pattern,select,b[route])==a[route],route
    assert len(removed)==3,route
print("Exactly two existing public pages changed; all other public bytes and 199 canonicals unchanged.")
