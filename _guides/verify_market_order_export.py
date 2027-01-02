"""Verify the scope without changing the existing canonical inventory."""
import sys
import re
from pathlib import Path
from verify_travel_export import files,sitemap
from test_market_order import CONFIG

base,head=map(Path,sys.argv[1:])
a,b=({k:v for k,v in files(root).items() if not k.startswith("_checks/")} for root in (base,head))
assert a.keys()==b.keys()
assert {k for k in a if a[k]!=b[k]}==set(CONFIG["paths"])
assert a["sitemap.xml"]==b["sitemap.xml"] and len(sitemap(a["sitemap.xml"]))==199
for route,title in zip(CONFIG["paths"],(CONFIG["enTitle"],CONFIG["frTitle"])):
    normalized,count=re.subn(rb'<section><h2>'+re.escape(title.encode())+rb'</h2>.*?</section>',b"",b[route])
    assert count==1 and normalized==a[route],route
print("Exactly two existing public pages changed; all other public bytes and 199 canonicals unchanged.")
