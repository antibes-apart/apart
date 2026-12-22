"""Private create-only Apart storage and bounded transport."""

import base64
import hashlib
import json
import re
import urllib.request
from decimal import Decimal


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def unique(pairs):
    valid(len(dict(pairs)) == len(pairs), "duplicate field")
    return dict(pairs)


def decode(raw):
    return json.loads(
        raw,
        object_pairs_hook=unique,
        parse_float=Decimal,
        parse_constant=lambda _: valid(False, "invalid constant"),
    )


def request(url, headers, body=None):
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=25) as res:
        raw = res.read(4_000_001)
        valid(res.status == 200 and len(raw) <= 4_000_000, "transport")
        return decode(raw)


STORAGE = "antibes-apart/seo-ops-private"
ROOT = "https://api.github.com/repos/" + STORAGE
MAX_REPORT = 900_000


def valid(ok, stage):
    if not ok:
        raise ValueError(stage)


def receipt(name, commit, body):
    valid(re.fullmatch(r"[a-f0-9]{40}", commit), "invalid private commit")
    return {
        "file": name,
        "storage_commit": commit,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
    }


def encode(obj):
    body = (
        json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
    ).encode()
    valid(len(body) <= MAX_REPORT, "report too large")
    return body


class Storage:
    def __init__(self, token):
        valid(bool(token), "missing storage secret")
        self.requester = urllib.request.build_opener(NoRedirect())
        self.headers = {
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        }
        meta = self.api("")
        valid(
            meta.get("full_name") == STORAGE
            and meta.get("private") is True
            and meta.get("visibility") == "private"
            and meta.get("default_branch") == "main"
            and meta.get("archived") is False,
            "verify private storage destination",
        )

    def api(self, path, body=None, expected=200):
        valid(
            not path
            or re.fullmatch(
                r"/contents/(reports|paid-research)/apart/[0-9-]{10}/(?:r[123]-(?:task-[1-8]|plan|receipt|claim|result)|[a-z-]+)[.]json([?]ref=[0-9a-f]{40})?",
                path,
            )
            or re.fullmatch(
                r"/contents/paid-research/apart/[0-9-]{10}/r[123]-reconciliation-[1-9][0-9]{0,19}(-provider|-diagnostic)?[.]json([?]ref=[0-9a-f]{40})?",
                path,
            )
            or re.fullmatch(
                r"/contents/deployments/apart/[0-9a-f]{40}/[1-9][0-9]{0,19}-[1-9][0-9]{0,5}[.]json([?]ref=[0-9a-f]{40})?",
                path,
            )
            or (
                body is None
                and re.fullmatch(
                    r"/contents/budget/apart/[0-9-]{10}/(?:r[123]-)?price[.]json[?]ref=[0-9a-f]{40}",
                    path,
                )
            ),
            "namespace",
        )
        req = urllib.request.Request(
            ROOT + path,
            headers=self.headers,
            data=None if body is None else json.dumps(body, allow_nan=False).encode(),
            method="GET" if body is None else "PUT",
        )
        # A GitHub request body base64-expands the file; it has a separate bound.
        with self.requester.open(req, timeout=20) as res:
            valid(res.status == expected, "GitHub status")
            raw = res.read(2_000_001)
        valid(len(raw) <= 2_000_000, "GitHub response size")
        return json.loads(raw)

    def put(self, path, obj):
        # Create-only: no supplied old SHA and no retries after ambiguous failure.
        body = encode(obj)
        result = self.api(
            "/contents/" + path,
            {
                "message": "Store Apart SEO report",
                "content": base64.b64encode(body).decode(),
                "branch": "main",
            },
            201,
        )
        commit = result["commit"]["sha"]
        result_receipt = receipt(path.rsplit("/", 1)[-1], commit, body)
        valid(self.read(path, commit) == body, "GitHub stored bytes mismatch")
        return result_receipt

    def current(self, path):
        return self._contents(path, self.api("/contents/" + path))

    def read(self, path, commit):
        valid(re.fullmatch(r"[a-f0-9]{40}", commit), "invalid private ref")
        return self._contents(path, self.api("/contents/" + path + "?ref=" + commit))

    @staticmethod
    def _contents(path, saved):
        valid(
            saved.get("path") == path
            and saved.get("type") == "file"
            and saved.get("encoding") == "base64",
            "GitHub read-back metadata",
        )
        body = base64.b64decode("".join(saved["content"].split()), validate=True)
        valid(
            len(body) == saved.get("size") and len(body) <= MAX_REPORT,
            "GitHub read-back size",
        )
        return body
