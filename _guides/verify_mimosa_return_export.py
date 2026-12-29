"""Only the two established public guide pages may change; compare exact expected bytes."""
from pathlib import Path
import sys

base, head = map(Path, sys.argv[1:])
routes = {"guides/mandelieu-mimosa-festival.html", "fr/guides/fete-mimosa-mandelieu.html"}
old = b"https://www.sncf-connect.com/train/horaires/antibes/mandelieu-la-napoule"
new = b"https://www.sncf-connect.com/train/horaires/mandelieu-la-napoule/antibes"
def public(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and not any(part.startswith(("_", ".")) for part in p.relative_to(root).parts)}
before, after = public(base), public(head)
assert before.keys() == after.keys()
assert {p for p in before if before[p] != after[p]} == routes
for route in routes:
    assert before[route].count(old) == 2
    assert after[route] == before[route].replace(old, new)
print("Two exact return-direction corrections; no other public bytes or sitemap changed.")
