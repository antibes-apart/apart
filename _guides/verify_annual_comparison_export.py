"""Pin exact public delta versus AA-B, no unrelated edits."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap, split_about

ORIGIN = "https://www.apartantibes.com"
ROUTES = {"/guides/voiles-antibes-or-monaco-grand-prix.html", "/fr/guides/voiles-antibes-ou-grand-prix-monaco.html"}

base, head = (files(Path(p)) for p in sys.argv[1:])
assert head.keys() - base.keys() == {r[1:] for r in ROUTES}
assert not base.keys() - head.keys()
assert {p for p in base if base[p] != head[p]} == {"about.html", "sitemap.xml"}
a,b = (sitemap(t["sitemap.xml"]) for t in (base,head))
assert (len(a),len(b)) == (139,141) and not a-b and b-a == {ORIGIN+p for p in ROUTES}
a,b,c = split_about(base["about.html"])
d,e,f = split_about(head["about.html"])
assert (a,b) == (d,e) and (len(c),len(f)) == (132,134)
assert c + type(c)(ROUTES) == f
print("Exact scope: 139→141 sitemap; 132→134 About; no changes to any other existing public file.")
