"""Exact Pages render proof, independent of temporary public-origin access."""
import io
import re
import tarfile
import zipfile
from datetime import datetime
from hashlib import sha256
from html import unescape
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from dispatch import REPO, REPO_ID
from evidence import ROOT, SITE, inventory
from private import NoRedirect, decode, request, valid

PAGES = 166215160
ACTIONS = f"https://api.github.com/repos/{REPO}/actions"
MAX_ZIP = 25_000_000
MAX_TAR = 80_000_000
MAX_PAGE = 2_000_000


def digest(body):
    return sha256(body).hexdigest()


def public_bytes(url):
    with build_opener(NoRedirect()).open(url, timeout=15) as response:
        valid(response.status == 200 and response.geturl() == url, "origin")
        body = response.read(MAX_PAGE + 1)
        valid(len(body) <= MAX_PAGE, "page size")
        return body


def artifact_metadata(item, proof, build):
    run = item["workflow_run"]
    valid(
        item["name"] == "github-pages" and type(item["id"]) is int and item["id"] > 0
        and type(item["size_in_bytes"]) is int and 0 < item["size_in_bytes"] <= MAX_ZIP
        and bool(re.fullmatch(r"sha256:[0-9a-f]{64}", item["digest"]))
        and run["id"] == proof["run"] and run["repository_id"] == REPO_ID
        and run["head_repository_id"] == REPO_ID and run["head_branch"] == "main"
        and run["head_sha"] == proof["commit"]
        and datetime.fromisoformat(build["started_at"]) <= datetime.fromisoformat(item["created_at"])
        <= datetime.fromisoformat(build["completed_at"]), "Pages artifact metadata",
    )
    return {k: item[k] for k in ("id", "digest", "size_in_bytes", "created_at")}


def artifact_download(item, headers):
    """Follow only the documented signed download redirect, without GitHub auth."""
    endpoint = f"{ACTIONS}/artifacts/{item['id']}/zip"
    opener = build_opener(NoRedirect())
    try:
        with opener.open(Request(endpoint, headers=headers), timeout=25):
            valid(False, "artifact redirect required")
    except HTTPError as error:
        valid(error.code == 302 and error.url == endpoint, "artifact redirect")
        signed = error.headers["Location"]
        error.close()
    url = urlsplit(signed)
    host = url.hostname or ""
    valid(url.scheme == "https" and not url.username and not url.password
          and url.port in (None, 443) and not url.fragment
          and (host.endswith(".blob.core.windows.net") or host.endswith(".actions.githubusercontent.com")),
          "artifact download host")
    with opener.open(Request(signed), timeout=30) as response:
        valid(response.status == 200 and response.geturl() == signed, "artifact download")
        body = response.read(MAX_ZIP + 1)
    return body


def metadata_from_html(body, url, lang):
    html = body.decode("utf-8")
    valid(re.findall(r'<link rel="canonical" href="([^"]+)"', html) == [url]
          and re.search(r'<html lang="(en|fr)"', html)[1] == lang
          and "noindex" not in html.lower(), "rendered canonical")
    pairs = re.findall(r'<link rel="alternate" hreflang="(en|fr)" href="([^"]+)"', html)
    valid(len(dict(pairs)) == len(pairs), "rendered hreflang")
    return dict(pairs), set(re.findall(r'href="([^"]+)"', unescape(html)))


def render_manifest(raw, item, proof, build, pages):
    """Verify exact GitHub archive; never extract to disk or accept partial site proof."""
    meta = artifact_metadata(item, proof, build)
    valid(len(raw) == meta["size_in_bytes"] and "sha256:" + digest(raw) == meta["digest"], "artifact digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        (part,) = z.infolist()
        valid(part.filename == "artifact.tar" and not part.flag_bits & 1
              and 0 < part.file_size <= MAX_TAR, "artifact archive")
        archive = z.read(part)
    rendered = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        members = {}
        for member in tar.getmembers():
            name = member.name.removeprefix("./")
            valid(name not in members and not name.startswith("/")
                  and ".." not in name.split("/") and "\\" not in name
                  and (member.isfile() or member.isdir()), "artifact entry")
            members[name] = member

        def read(name):
            member = members[name]
            valid(member.isfile() and member.size <= MAX_PAGE, "artifact page")
            return tar.extractfile(member).read()

        sitemap = read("sitemap.xml")
        valid(sitemap == (ROOT / "sitemap.xml").read_bytes(), "rendered sitemap")
        for url, page in pages.items():
            path = url.removeprefix(SITE) or "index.html"
            source = (ROOT / path).read_bytes()
            body = read(path)
            valid(digest(source) == page["sha256"], "source content")
            alternates, links = metadata_from_html(body, url, page["language"])
            expected, _ = metadata_from_html(source, url, page["language"])
            valid(alternates == expected, "rendered alternates")
            rendered[url] = dict(source_sha256=page["sha256"], rendered_sha256=digest(body),
                                 alternates=alternates, language=page["language"],
                                 linked_sources=sorted(links & page["sources"].keys()))
    for url, entry in rendered.items():
        for lang, link in entry["alternates"].items():
            valid(link in rendered and rendered[link]["language"] == lang
                  and rendered[link]["alternates"].get(entry["language"]) == url, "rendered reciprocal")
    return dict(schema="apart-pages-render/1", deployment=dict(proof), artifact=meta, build=build,
                sitemap_sha256=digest(sitemap), pages=rendered)


def proof_path(proof):
    return f"deployments/apart/{proof['commit']}/{proof['run']}-{proof['attempt']}.json"


def exact_deployment(env, expected):
    sha = env["GITHUB_SHA"]
    headers = {"Authorization": "Bearer " + env["GITHUB_TOKEN"]}
    (latest,) = request(f"{ACTIONS}/workflows/{PAGES}/runs?branch=main&per_page=1", headers)["workflow_runs"]
    run, attempt = latest["id"], latest["run_attempt"]
    proof = dict(run=run, attempt=attempt, commit=sha)
    valid(proof == expected and latest["repository"]["id"] == REPO_ID
          and latest["event"] == "dynamic" and latest["workflow_id"] == PAGES
          and latest["path"] == "dynamic/pages/pages-build-deployment"
          and latest["head_branch"] == "main" and latest["head_sha"] == sha
          and latest["status"] == "completed" and latest["conclusion"] == "success", "Pages")
    jobs = request(f"{ACTIONS}/runs/{run}/attempts/{attempt}/jobs", headers)["jobs"]
    build = None
    for name in ("build", "deploy"):
        (job,) = [j for j in jobs if j["name"] == name]
        valid(job["run_id"] == run and job["run_attempt"] == attempt
              and job["head_sha"] == sha and job["conclusion"] == "success", "Pages " + name)
        if name == "build":
            build = {k: job[k] for k in ("id", "started_at", "completed_at")}
    return proof, headers, build


def durable_manifest(store, proof, headers, build, pages):
    path = proof_path(proof)
    items = request(f"{ACTIONS}/runs/{proof['run']}/artifacts?name=github-pages&per_page=100", headers)["artifacts"]
    valid(len(items) <= 1, "ambiguous Pages artifact")
    item = items[0] if items else None
    meta = artifact_metadata(item, proof, build) if item else None
    try:
        manifest = decode(store.current(path))
    except HTTPError as error:
        valid(error.code == 404, "private artifact proof access")
        valid(item is not None and item["expired"] is False, "render proof missing or expired")
        manifest = render_manifest(artifact_download(item, headers), item, proof, build, pages)
        try:
            store.put(path, manifest)
        except HTTPError as conflict:
            valid(conflict.code in (409, 422), "private artifact proof write")
            valid(decode(store.current(path)) == manifest, "private artifact proof race")
    valid(manifest["schema"] == "apart-pages-render/1" and manifest["deployment"] == proof
          and manifest["build"] == build
          and manifest["sitemap_sha256"] == digest((ROOT / "sitemap.xml").read_bytes())
          and set(manifest["pages"]) == set(pages)
          and (meta is None or manifest["artifact"] == meta), "durable render proof")
    art = manifest["artifact"]
    valid(type(art["id"]) is int and art["id"] > 0
          and type(art["size_in_bytes"]) is int and 0 < art["size_in_bytes"] <= MAX_ZIP
          and re.fullmatch(r"sha256:[0-9a-f]{64}", art["digest"])
          and datetime.fromisoformat(build["started_at"]) <= datetime.fromisoformat(art["created_at"])
          <= datetime.fromisoformat(build["completed_at"]), "durable artifact identity")
    return manifest


def deployment(env, plan, evidence, day, store):
    proof, headers, build = exact_deployment(env, plan["deployment"])
    pages = inventory(day)
    manifest = durable_manifest(store, proof, headers, build, pages)
    checked, rendered = {}, {}
    for url in sorted({row["url"] for row in plan["selections"]}):
        valid(url in pages and pages[url] == evidence["pages"][url] and pages[url]["current"], "page evidence")
        file = ROOT / (url.removeprefix(SITE) or "index.html")
        valid(file.resolve().is_relative_to(ROOT) and not file.is_symlink(), "file")
        entry = manifest["pages"][url]
        source = file.read_bytes()
        expected, _ = metadata_from_html(source, url, pages[url]["language"])
        valid(digest(source) == pages[url]["sha256"] == entry["source_sha256"]
              and entry["language"] == pages[url]["language"] and expected == entry["alternates"]
              and re.fullmatch(r"[0-9a-f]{64}", entry["rendered_sha256"]), "rendered page pin")
        for row in plan["selections"]:
            if row["url"] == url and row.get("context_source"):
                valid(row["context_source"] in entry["linked_sources"], "rendered context pin")
        rendered[url] = entry["rendered_sha256"]
        try:
            valid(digest(public_bytes(url)) == entry["rendered_sha256"], "deployed content")
            checked[url] = "origin"
        except HTTPError as error:
            valid(error.code == 403 and error.url == url, "origin unavailable")
            checked[url] = "artifact-verified-origin-403"
        except URLError as error:
            valid(isinstance(error.reason, TimeoutError), "origin unavailable")
            checked[url] = "artifact-verified-origin-timeout"
        except TimeoutError:
            checked[url] = "artifact-verified-origin-timeout"
    return dict(**proof, checked=checked, rendered_sha256=rendered, artifact=manifest["artifact"])


if __name__ == "__main__":
    # Offline operator capture for each successfully verified native Pages deploy.
    # Inputs: exact API build job, artifact metadata and downloaded ZIP.
    import argparse
    import subprocess
    from datetime import date
    from pathlib import Path
    from private import encode

    parser = argparse.ArgumentParser(description="Capture exact private Pages render proof")
    parser.add_argument("artifact", type=Path)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("build_job", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    job = decode(args.build_job.read_bytes())
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    valid(job["name"] == "build" and job["conclusion"] == "success" and job["head_sha"] == commit,
          "source checkout/build")
    proof = dict(run=job["run_id"], attempt=job["run_attempt"], commit=commit)
    build = {k: job[k] for k in ("id", "started_at", "completed_at")}
    manifest = render_manifest(args.artifact.read_bytes(), decode(args.metadata.read_bytes()), proof, build, inventory(args.as_of))
    args.output.write_bytes(encode(manifest))
    print(proof_path(proof))
