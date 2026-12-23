"""Offline scoped review queue for published festive and winter source evidence.

This is a private planning utility: no web fetch, renewal, schedule or publication.
It does not cover annual/Cannes, travel claims, property data or Search Console.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import date
from html import escape
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from build import ORIGIN, build, eligible_data, parse_date, site_manifest
from pipeline import check

SCOPE = ("festive", "winter")
ATTENTION = ("review_now", "due_soon", "investigate", "historical_scope_ended",
             "withdrawn_advisory", "not_yet_effective", "none")


def effective_window(record, as_of, approval=None, replacement=None):
    """Match the selected source review, never stretch an unrenewed interval.

    Festive renewals preserve the original interval. Winter replacements belong
    to one approved event and are selected only from their own start date.
    Unrenewed winter evidence is bounded by the base release dates.
    """
    if record is None:
        return None
    if replacement and as_of >= parse_date(replacement["reviewed_on"]):
        record = replacement
        approval = None
    start, end = map(parse_date, (record["reviewed_on"], record["expires_on"]))
    if "renewal" in record:
        fresh = record["renewal"]
        begin, finish = map(parse_date, (fresh["reviewed_on"], fresh["expires_on"]))
        check(end < begin <= finish and (finish - begin).days <= 30, "Invalid source renewal")
        if as_of >= begin:
            start, end = begin, finish
    source_start, source_end = start, end
    if approval:
        start = max(start, parse_date(approval["reviewed_on"]))
        end = min(end, parse_date(approval["expires_on"]))
    check(start <= end and (end-start).days <= 30, "Invalid source review window")
    return start, end, record, source_start, source_end


def classify(window, as_of, event_end, lead_days, advisory=False):
    """Return review validity independent of the actual programme date."""
    if window is None:
        return dict(source_state="unknown", source_reviewed_on=None, source_expires_on=None,
                    effective_review_start=None, effective_expires_on=None,
                    days_until_expiry=None, attention="investigate")
    lo, hi, _, source_start, source_end = window
    days = (hi-as_of).days
    state = "future" if as_of < lo else "stale" if as_of > hi else "current"
    if event_end and as_of > event_end:
        attention = "historical_scope_ended"
    elif advisory and state == "stale":
        attention = "withdrawn_advisory"
    elif state == "future":
        attention = "not_yet_effective"
    elif state == "stale":
        attention = "review_now"
    elif days <= lead_days:
        attention = "due_soon"
    else:
        attention = "none"
    return dict(source_state=state, source_reviewed_on=source_start.isoformat(), source_expires_on=source_end.isoformat(),
                effective_review_start=lo.isoformat(), effective_expires_on=hi.isoformat(),
                days_until_expiry=days, attention=attention)


def programme_state(edition, as_of):
    if edition["status"] != "confirmed":
        return edition["status"]
    if not edition["parts"]:
        return "unknown"
    first = edition["parts"][0]
    start, end = parse_date(first["start"]), parse_date(first["end"])
    return "ended" if as_of > end else "upcoming" if as_of < start else "running"


def rows_for(manifest, as_of, lead_days):
    check(0 <= lead_days <= 90, "Invalid review lead window")
    rows = []
    primaries = {}
    for registry in SCOPE:
        raw = manifest[registry]
        approval = manifest[registry+"_release"]
        pins = approval["routes"]
        records = {e["id"]:e for e in raw["events"]}
        landing = "riviera-christmas-markets" if registry == "festive" else raw["landing"]
        expected = {key:{lang:page["route"] for lang,page in event["locales"].items()}
                    for key,event in records.items() if event["locales"]}
        if registry == "festive":
            expected[landing] = {lang:page["route"] for lang,page in raw["hub"].items()}
        check(expected == pins, "Calendar release scope mismatch")
        for key,event in records.items():
            detail = pins.get(key)
            edition = max(event["editions"], key=lambda e:e["year"])
            state = programme_state(edition, as_of)
            parts = edition["parts"]
            end = parse_date(parts[0]["end"]) if state in ("upcoming","running","ended") and parts else None
            event_renewals = approval.get("renewals",{}).get(key,{}) if registry=="winter" else {}
            def add(context, source_id, routes, part=None, *, advisory=False):
                # Cancelled/unannounced events do not acquire a new period from elapsed dates.
                bound = parse_date(part["end"]) if part else end
                src = raw["sources"].get(source_id)
                window = effective_window(src, as_of, approval if registry=="winter" else None,
                                          event_renewals.get(source_id))
                validity = classify(window, as_of, bound, lead_days, advisory)
                if state in ("cancelled","unannounced"):
                    validity["attention"] = "none"
                actual = window[2] if window else {}
                row = {"registry":registry,"owner":key,"context":context,"source_id":source_id,
                       "source_url":actual.get("url"),"publisher":actual.get("publisher"),
                       "routes":sorted(set(routes)),"programme_state":state,"edition_year":edition["year"],
                       "scope_end":bound.isoformat() if bound else None,**validity}
                if advisory:
                    row["fallback_kind"] = "withdraw_advisory"
                elif context.startswith("part-"):
                    row["fallback_kind"] = "withdraw_dates_or_ticket_status"
                else:
                    row["fallback_kind"] = "source_link_or_generic_access"
                rows.append(row)
                return row
            local_routes = list(detail.values()) if detail else []
            for index,part in enumerate(parts):
                if index > 0 and not detail:
                    continue # hub-only records display the first schedule only.
                route_list = local_routes + (list(pins[landing].values()) if index == 0 else [])
                row = add(f"part-{index+1}/programme",part["source"],route_list,part)
                if index == 0:
                    primaries[(registry,key)] = (row,part,detail,pins[landing],event["city"])
                if part.get("booking") and detail:
                    add(f"part-{index+1}/booking",part["booking"]["source"],local_routes,part)
            if detail:
                add("access",event["access_source"],local_routes)
                if registry=="winter":
                    add("return",event["return_source"],local_routes)
                for number,advisory in enumerate(event.get("advisories",[]),1):
                    add(f"advisory-{number}",advisory["source"],local_routes,advisory=True)
        if registry=="festive":
            # Actual shared operator link is not a last-train or availability assertion.
            source_id=raw["rail_source"]
            latest=max(parse_date(p["end"]) for event in records.values()
                       for ed in event["editions"] if ed["status"]=="confirmed" for p in ed["parts"])
            window=effective_window(raw["sources"].get(source_id),as_of)
            actual=window[2] if window else {}
            rows.append({"registry":registry,"owner":landing,"context":"shared-operator-link",
                         "source_id":source_id,"source_url":actual.get("url"),"publisher":actual.get("publisher"),
                         "routes":sorted({route for pair in pins.values() for route in pair.values()}),
                         "programme_state":"planning_link_only","edition_year":None,"scope_end":latest.isoformat(),
                         "fallback_kind":"source_link_or_generic_access",
                         **classify(window,as_of,latest,lead_days)})
    return rows, primaries


def observed_primary(html, part, lang, city=None):
    """Inspect only the correct card, not another city sharing the date."""
    if city is not None:
        match=re.search(r'<li><h3>'+re.escape(escape(city))+r'</h3>(.*?)</li>',html,re.S)
    else:
        title=re.escape(escape(part["title"][lang]))
        match=re.search(r'<li><h3>[^<]*'+title+r'</h3>(.*?)</li>',html,re.S)
    if not match:
        return False
    return all(f'datetime="{part[edge]}"' in match.group(1) for edge in ("start","end"))


def verify_render(manifest, primaries, as_of):
    """Rebuild the approved site locally and reconcile exact route pins and primary dates."""
    selected=[]
    total=0
    with TemporaryDirectory() as work:
        out=Path(work)/"release"
        build(out,manifest,eligible_data(as_of),release_requested=True,render_pages=True,inventory=selected)
        urls=[node.text for node in ElementTree.parse(out/"sitemap.xml").findall(".//{*}loc")]
        check(len(urls)==len(set(urls)),"Duplicate sitemap URL")
        total=len(urls)
        for registry in SCOPE:
            for pair in manifest[registry+"_release"]["routes"].values():
                for lang,route in pair.items():
                    html=(out/route.lstrip("/")).read_text()
                    check(ORIGIN+route in urls and f'rel="canonical" href="{ORIGIN}{route}"' in html,
                          "Calendar canonical missing from rendered sitemap")
                    for alternate,target in pair.items():
                        check(f'hreflang="{alternate}" href="{ORIGIN}{target}"' in html,
                              "Calendar reciprocal alternates missing")
        for (registry,key),(row,part,detail,landing,city) in primaries.items():
            expected=row["source_state"]=="current" and row["programme_state"] in ("upcoming","running")
            actual={}
            # A winter comparison is deduplicated by actual detail owner; hub-only
            # festive records have a city-specific card instead of a detail pair.
            for lang,route in (detail or landing).items():
                html=(out/route.lstrip("/")).read_text()
                actual[lang]=observed_primary(html,part,lang,city if detail is None else None)
                check(actual[lang] == expected, f"Primary date render mismatch: {registry}/{key}/{lang}")
            row["primary_date_markers_visible"]=actual
    return total


def report(as_of, lead_days=7, manifest=None):
    manifest=manifest or site_manifest()
    rows,primaries=rows_for(manifest,as_of,lead_days)
    total=verify_render(manifest,primaries,as_of)
    groups=defaultdict(list)
    for row in rows:
        groups[(row["registry"],row["source_id"],row["source_url"])].append(row)
    # Only genuinely expired/pending evidence needs action; one source may serve many cards.
    rank={state:index for index,state in enumerate(ATTENTION)}
    queue=[]
    for (registry,source,url), refs in sorted(groups.items(),key=lambda x:tuple(str(y or "") for y in x[0])):
        attention=min((r["attention"] for r in refs),key=lambda a:rank[a])
        relevant = [r for r in refs if r["attention"] in ("review_now","due_soon","none") and
                    r["programme_state"] not in ("cancelled","unannounced","ended") and r["effective_expires_on"]]
        due = min((r["effective_expires_on"] for r in relevant),default=None)
        queue.append({"registry":registry,"source_id":source,"source_url":url,"attention":attention,
                      "review_due_on":due,
                      "contexts":sorted({f'{r["owner"]}:{r["context"]}' for r in refs}),
                      "owners":sorted({r["owner"] for r in refs}),
                      "routes":sorted({path for r in refs for path in r["routes"]}),
                      "source_review_windows":sorted({(r["source_reviewed_on"],r["source_expires_on"]) for r in refs},
                                                    key=lambda x:tuple(str(y or "") for y in x)),
                      "effective_review_windows":sorted({(r["effective_review_start"],r["effective_expires_on"]) for r in refs},
                                                       key=lambda x:tuple(str(y or "") for y in x))})
    upcoming = sorted({q["review_due_on"] for q in queue if q["review_due_on"] and q["review_due_on"]>=as_of.isoformat()})
    fingerprints = {key:hashlib.sha256(json.dumps(manifest[key],ensure_ascii=False,sort_keys=True,
                                                separators=(",",":")).encode()).hexdigest()
                    for registry in SCOPE for key in (registry,registry+"_release")}
    return {"version":1,"as_of":as_of.isoformat(),"source_fingerprints_canonical_json_sha256":fingerprints,"lead_days":lead_days,"scope":list(SCOPE),
            "excluded_scope":["annual and Cannes events","other travel or tourism evidence",
                              "live origin and indexation","property/commercial or GSC evidence"],
            "render_reconciled":True,"sitemap_count":total,"primary_events_checked":len(primaries),
            "occurrences":len(rows),"unique_source_records":len(queue),"next_pending_expiry":upcoming[0] if upcoming else None,
            "attention_counts":dict(Counter(r["attention"] for r in queue)),"queue":queue,"rows":rows}


def verified_source_revision():
    """Return exact Git HEAD only when the relevant checkout input files are clean."""
    root=Path(__file__).resolve().parent.parent
    paths=["_guides/festive.json","_guides/festive-release.json","_guides/winter.json","_guides/winter-release.json",
           "_guides/festive.py","_guides/winter.py","_guides/build.py","sitemap.xml"]
    try:
        if subprocess.run(["git","diff","--quiet","HEAD","--",*paths],cwd=root).returncode:
            return None
        return subprocess.check_output(["git","rev-parse","--verify","HEAD"],cwd=root,text=True).strip()
    except (OSError,subprocess.CalledProcessError):
        return None


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--as-of",required=True,type=parse_date)
    parser.add_argument("--lead-days",type=int,default=7)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    payload=report(args.as_of,args.lead_days)
    payload["clean_source_revision"]=verified_source_revision()
    args.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n")
    print(f'{payload["occurrences"]} references; {payload["unique_source_records"]} source records; '
          f'{payload["primary_events_checked"]} primary event cards; {payload["attention_counts"]}')
if __name__=="__main__":
    main()
