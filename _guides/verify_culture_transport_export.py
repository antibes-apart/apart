"""Only the explicit museum/transport reciprocal decision paragraphs may differ."""
from pathlib import Path
import sys
from verify_travel_export import files, sitemap
from build import ORIGIN, ROOT
from post_research_links import render_link
from pipeline import read_json

PAIRS={
    "five-day-cultural-stay":{"en":"guides/five-day-cultural-antibes-itinerary.html","fr":"fr/guides/itineraire-culturel-5-jours-antibes.html"},
    "nice-cimiez-museums":{"en":"guides/day-trip-nice-cimiez-museums-from-antibes.html","fr":"fr/guides/excursion-musees-cimiez-nice-depuis-antibes.html"},
    "riviera-transport-pass":{"en":"guides/french-riviera-transport-pass.html","fr":"fr/guides/pass-transports-cote-azur.html"},
}
PATHS={p for pair in PAIRS.values() for p in pair.values()}

def verify(before, after, *, expected_count=175):
    a,b=files(before),files(after)
    assert a.keys()==b.keys()
    delta={p for p in a if a[p]!=b[p]}
    assert delta==PATHS,delta
    assert a["sitemap.xml"]==b["sitemap.xml"]
    assert len(sitemap(a["sitemap.xml"]))==expected_count
    links=read_json(ROOT/"culture-transport-links.json")["links"]
    for owner,pair in PAIRS.items():
        for lang,path in pair.items():
            body=b[path]
            for link in (x for x in links if x["source"]==owner):
                destination="/"+PAIRS[link["target"]][lang]
                paragraph=render_link(link,lang,destination).encode()
                assert body.count(paragraph)==1,path
                assert body.count(f'href="{destination}"'.encode())==1,path
                body=body.replace(paragraph,b"")
            assert body==a[path],path
            assert b[path].count(b'data-enquiry-surface="guide"')==1
    print("Eight exact localized reciprocal links, six existing pages, unchanged sitemap and all other bytes.")

if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
