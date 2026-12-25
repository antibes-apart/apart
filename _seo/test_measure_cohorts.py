"""Offline-only metrics fixtures; no credential, provider, or workflow access."""
import csv
import io
import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

from measure_cohorts import ROOT, ORIGIN, LABELS, digest, read_evidence, read_inventory, summarize


def row(keys, clicks, impressions, position):
    return dict(keys=keys, clicks=clicks, impressions=impressions, ctr=0, position=position)


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        self.home = ORIGIN + "/"
        self.a = ORIGIN + "/a.html"
        self.b = ORIGIN + "/b.html"
        self.identity = {"schema": "apart/1", "run": "123", "cycle": "2026-12-22"}
        self.data = {
            "property": ORIGIN + "/",
            "period": {"startDate": "2026-11-21", "endDate": "2026-12-18",
                       "dataState": "final", "type": "web", "rowLimit": 600},
            "pages": {self.home: {}, self.a: {}},
            "tables": {
                "page,country": [row([self.home, "fra"], 1, 5, 2),
                                 row([self.a, "fra"], 0, 7, 10),
                                 row([self.a, "gbr"], 1, 3, 20)],
                "query,page,country": [row(["example safe query", self.b, "gbr"], 0, 2, 4)],
                "country,device": [row(["fra", "MOBILE"], 1, 10, 4)],
                "date": [row(["2026-11-21"], 2, 18, 5)],
            },
        }
        self.report = {"identity": self.identity, "data": self.data}
        self.blob = (json.dumps(self.report) + "\n").encode()
        self.receipt = {"identity": self.identity, "evidence": {"file":"evidence.json",
                        "bytes":len(self.blob),"sha256":digest(self.blob)}}
        fields = ["route", "language", "intent_owner", "publication_cohort", *LABELS]
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(fields)
        writer.writerow(["/", "en", "home", "core", "", "", ""])
        writer.writerow(["/a.html", "en", "a", "pr45", "A", "F", ""])
        writer.writerow(["/b.html", "fr", "b", "pr46", "", "", "B"])
        self.inventory = output.getvalue().encode()
        self.sitemap = ("<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in (self.home,self.a,self.b))
                        + "</urlset>").encode()

    def test_exact_pins_and_inventory(self):
        self.assertEqual(read_evidence(self.blob,self.receipt), self.report)
        with self.assertRaisesRegex(ValueError, "byte pin"):
            read_evidence(self.blob+b" ", self.receipt)
        with self.assertRaisesRegex(ValueError, "sitemap differ"):
            read_inventory(self.inventory,self.sitemap.replace(b"/a.html",b"/c.html"))

    def test_missing_page_and_sitewide_device_are_not_zero_or_page_metrics(self):
        report = summarize(read_evidence(self.blob,self.receipt),read_inventory(self.inventory,self.sitemap))
        pages = {p["canonical"]:p for p in report["pages"]}
        self.assertEqual(pages[self.a]["page_country_observed"]["impressions"],10)
        self.assertEqual(pages[self.a]["page_country_observed"]["impression_weighted_position"],13)
        self.assertIsNone(pages[self.b]["page_country_observed"])
        self.assertEqual(pages[self.b]["query_observed"]["impressions"],2)
        self.assertEqual(report["sitewide_date_observed"]["impressions"],18)
        self.assertEqual(report["observed_page_country_all_returned"]["impressions"],15)
        self.assertEqual(report["cohorts"]["next60_enrichment_cohort"]["A"]["observed_page_country"]["impressions"],10)
        self.assertEqual(report["cohorts"]["next60_link_cohort"]["F"]["observed_page_country"]["impressions"],10)
        self.assertIsNone(report["cohorts"]["followup50_cohort"]["B"]["observed_page_country"])
        self.assertEqual(report["source_inventory"]["current_only"],1)
        self.assertEqual(report["sitewide_country_device_rows"][0]["keys"],["fra","MOBILE"])
        self.assertIsNone(report["page_device_metrics"])
        self.assertIsNone(report["indexation"])
        self.assertIsNone(report["confirmed_orders"])

    def test_sample_limit_and_unmatched_rows_are_visible(self):
        self.data["period"]["rowLimit"] = 3
        self.data["tables"]["query,page,country"].append(row(["other", ORIGIN+"/deleted.html", "fra"],0,1,1))
        report = summarize(self.report, read_inventory(self.inventory,self.sitemap))
        self.assertTrue(report["coverage"]["page,country"]["possibly_truncated"])
        self.assertEqual(report["unmatched_rows"]["query_page_country"],1)
        self.assertIsNone(report["cohorts"]["followup50_cohort"]["B"]["observed_page_country"])


    def test_exact_release_inventory_cli_tracks_separate_cohorts(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "inventory.csv"
            subprocess.run([sys.executable, "-B", str(ROOT / "_guides/canonical_inventory.py"),
                            str(ROOT), str(out), "--as-of", "2026-12-22"], check=True,
                           cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            rows = read_inventory(out.read_bytes(), (ROOT / "sitemap.xml").read_bytes())
            self.assertEqual(len(rows), 199)
            self.assertEqual(Counter(row["language"] for row in rows.values()), {"en":101,"fr":98})
            self.assertEqual(Counter(row["next60_link_cohort"] for row in rows.values()), {"":193,"F":6})
            self.assertEqual(Counter(row["followup50_cohort"] for row in rows.values()),
                             {"":183,"A":4,"B":4,"C":4,"D":4})


if __name__ == "__main__":
    unittest.main()
