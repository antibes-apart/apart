import copy
import hashlib
import json
import unittest

from compare_deployments import compare, digest, read_manifest

ORIGIN = "https://www.apartantibes.com"
H0, H1, H2 = "a"*64, "b"*64, "c"*64
C0, C1 = "a"*40, "b"*40
A, B, C, D = (ORIGIN + "/guides/" + x + ".html" for x in ("a", "b", "c", "d"))
HOME = ORIGIN + "/"


def owner(url, sha=H0):
    return dict(source_sha256=sha, rendered_sha256=sha, language="en",
                alternates={"en": url}, linked_sources=[])


def fixture(day, commit, run, pages):
    return dict(schema="apart-pages-render/1",
                deployment=dict(commit=commit, run=run, attempt=1),
                artifact=dict(id=run+10, size_in_bytes=100, digest="sha256:"+H0,
                              created_at=day+"T08:00:01Z"),
                build=dict(id=run+20, started_at=day+"T08:00:00Z",
                           completed_at=day+"T08:00:02Z"),
                sitemap_sha256=H1, pages=pages)


def encode(m):
    return json.dumps(m).encode("utf-8")


def read(m):
    raw=encode(m)
    d=m["deployment"]
    return read_manifest(raw, digest(raw), d["commit"], d["run"], d["attempt"])


class DeploymentDelta(unittest.TestCase):
    def setUp(self):
        self.before = fixture("2026-12-22", C0, 1, {A:owner(A),B:owner(B),C:owner(C),HOME:owner(HOME)})
        self.after = fixture("2026-12-23", C1, 2, copy.deepcopy(self.before["pages"]))

    def test_exact_five_classes_and_unchanged_core(self):
        self.after["pages"][A]["rendered_sha256"]=H1
        self.after["pages"][B]["source_sha256"]=H2
        del self.after["pages"][C]
        self.after["pages"][D]=owner(D)
        result=compare(read(self.before),read(self.after))
        self.assertEqual(result["counts"], dict(added=1,removed=1,source_changed=1,render_only=1,metadata_only=0,unchanged=1))
        self.assertTrue(result["sitemap_unchanged"])
        self.assertNotIn(HOME, [x["canonical"] for x in result["changes"]])
        self.assertEqual(result["before_count"],4)
        self.assertEqual(result["after_count"],4)

    def test_render_only_is_not_automatically_attributed_to_expiry(self):
        self.before["pages"][A]["linked_sources"]=["https://example.org/old"]
        self.after["pages"][A]["linked_sources"]=["https://example.org/new"]
        self.after["pages"][A]["rendered_sha256"]=H1
        r=compare(read(self.before),read(self.after))
        self.assertEqual(r["counts"]["render_only"],1)
        self.assertEqual(r["changes"][0]["linked_sources_removed"],["https://example.org/old"])
        self.assertEqual(r["changes"][0]["linked_sources_added"],["https://example.org/new"])
        self.assertIn("does not identify a cause",r["interpretation"][1])

    def test_metadata_only_and_source_precedence(self):
        self.after["pages"][A]["linked_sources"]=["https://example.org/new"]
        self.after["pages"][B]["source_sha256"]=H1
        self.after["pages"][B]["rendered_sha256"]=H2
        self.after["sitemap_sha256"]=H2
        r=compare(read(self.before),read(self.after))
        self.assertEqual(r["counts"]["metadata_only"],1)
        self.assertEqual(r["counts"]["source_changed"],1)
        self.assertFalse(r["sitemap_unchanged"])

    def test_byte_and_identity_pins(self):
        raw=encode(self.before)
        with self.assertRaisesRegex(ValueError,"byte pin"):
            read_manifest(raw+" ".encode(),digest(raw),C0,1,1)
        for args in [(C1,1,1),(C0,2,1),(C0,1,2)]:
            with self.assertRaisesRegex(ValueError,"identity"):
                read_manifest(raw,digest(raw),*args)

    def test_bad_manifest_and_scope_rejected(self):
        examples=[
            ("schema", "unexpected"),
            ("sitemap_sha256", "invalid"),
            ("pages", {"https://foreign.example/x.html":owner(A)}),
            ("pages", {A:dict(owner(A),language="de")}),
            ("pages", {A:dict(owner(A),alternates={"en":B})}),
            ("pages", {A:dict(owner(A),linked_sources=["http://example.org/old"])}),
            ("pages", {A:dict(owner(A),linked_sources=["https://user:pass@example.org/old"])}),
            ("pages", {A:dict(owner(A),source_sha256="broken")}),
        ]
        for key,value in examples:
            candidate=copy.deepcopy(self.before)
            candidate[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                read(candidate)

    def test_artifact_window_and_build_direction(self):
        self.after["artifact"]["created_at"]="2026-12-23T09:00:00Z"
        with self.assertRaisesRegex(ValueError,"outside"):
            read(self.after)
        self.after["artifact"]["created_at"]="2026-12-23T08:00:01Z"
        with self.assertRaisesRegex(ValueError,"Reverse"):
            compare(read(self.after),read(self.before))
        with self.assertRaisesRegex(ValueError,"Same deployment"):
            compare(read(self.before),read(self.before))

    def test_duplicate_json_keys(self):
        raw=encode(self.before).replace(b'"schema":',b'"schema":"apart-pages-render/1","schema":',1)
        with self.assertRaisesRegex(ValueError,"Duplicate JSON key"):
            read_manifest(raw,digest(raw),C0,1,1)


if __name__ == "__main__":
    unittest.main()
