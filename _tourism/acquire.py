"""Opt-in fetch for the fixed Insee COG edition. Offline builds never use HTTP."""
import csv
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

URL = "https://www.insee.fr/fr/statistiques/fichier/8740222/v_commune_2026.csv"
PUBLISHED = "2026-02-24"
LIMIT = 8 * 1024 * 1024
CACHE_SECONDS = 24 * 3600
MAX_ATTEMPTS = 3
MAX_WAIT = 30
RETRYABLE = {408, 429, 500, 502, 503, 504}


def insee_records(raw, observed_on):
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    if not {"TYPECOM", "COM", "LIBELLE", "DEP", "REG"} <= set(rows.fieldnames or ()):
        raise ValueError("Unexpected Insee COG CSV headers")
    matches = [row for row in rows if row["TYPECOM"] == "COM" and row["COM"] == "06004"]
    if len(matches) != 1:
        raise ValueError(f"Expected one Antibes COG row, found {len(matches)}")
    row = matches[0]
    if observed_on < date.fromisoformat(PUBLISHED) or not row["LIBELLE"] or (
        row["DEP"] != "06" or row["REG"] != "93"
    ):
        raise ValueError("Unexpected Antibes geography in the 2026 Insee COG")
    return [{
        "id": "area:insee:06004",
        "source": "insee-cog",
        "url": URL,
        "observed_on": observed_on.isoformat(),
        "updated_on": PUBLISHED,
        "confidence": "high",
        "fields": {"name.fr": row["LIBELLE"], "department_code": row["DEP"],
                   "region_code": row["REG"]},
    }]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def retry_delay(headers, attempt, now):
    raw = headers.get("Retry-After")
    delay = 2 ** (attempt + 1)
    if raw:
        try:
            requested = int(raw) if raw.isascii() and raw.isdigit() else (
                parsedate_to_datetime(raw).timestamp() - now)
            delay = max(delay, requested)
        except (ValueError, TypeError, OverflowError):
            pass
    return delay


def read_cache(cache):
    metadata = cache / "insee-cog.json"
    if not metadata.exists():
        return None
    entry = json.loads(metadata.read_text(encoding="utf-8"))
    checksum = entry["sha256"]
    if (not isinstance(checksum, str) or len(checksum) != 64
            or any(c not in "0123456789abcdef" for c in checksum)):
        raise ValueError("Invalid Insee cache checksum")
    raw = (cache / f"insee-{checksum}.csv").read_bytes()
    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError("Insee cache content failed checksum verification")
    return entry


def download(entry, cooldown, opener, now, sleep):
    headers = {"Accept": "text/csv, application/octet-stream", "User-Agent": "Apart-Tourism/1.0"}
    if entry:
        for header, name in (("If-None-Match", "etag"), ("If-Modified-Since", "last_modified")):
            if entry[name]:
                headers[header] = entry[name]
    request = Request(URL, headers=headers)
    for attempt in range(MAX_ATTEMPTS):
        if cooldown.exists():
            delay = float(cooldown.read_text(encoding="ascii")) - now()
            if delay > MAX_WAIT:
                raise ValueError("Insee asked for a longer delay; try again after Retry-After")
            if delay > 0:
                sleep(delay)
        atomic_write(cooldown, str(now() + 2).encode("ascii"))
        try:
            with opener.open(request, timeout=10) as response:
                if response.status != 200:
                    raise ValueError(f"Unexpected Insee status {response.status}")
                raw = response.read(LIMIT + 1)
                if len(raw) > LIMIT:
                    raise ValueError("Insee response exceeded 8 MiB")
                return raw, response.headers
        except HTTPError as error:
            with error:
                if error.code == 304 and entry:
                    return None, error.headers
                if error.code not in RETRYABLE:
                    raise
                delay = retry_delay(error.headers, attempt, now())
                atomic_write(cooldown, str(now() + delay).encode("ascii"))
                if delay > MAX_WAIT or attempt == MAX_ATTEMPTS - 1:
                    raise
        except (URLError, TimeoutError, ConnectionError) as error:
            reason = error.reason if isinstance(error, URLError) else error
            transient = (isinstance(reason, (TimeoutError, ConnectionError))
                         or (isinstance(reason, socket.gaierror) and reason.errno == socket.EAI_AGAIN))
            if not transient:
                raise
            if attempt == MAX_ATTEMPTS - 1:
                raise
            atomic_write(cooldown, str(now() + 2 ** (attempt + 1)).encode("ascii"))


def refresh_insee(cache, *, opener=None, now=time.time, sleep=time.sleep):
    cache = cache.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    with (cache / ".insee.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = read_cache(cache)
        if previous and 0 <= now() - previous["checked_at"] < CACHE_SECONDS:
            entry, status = previous, "cache-hit"
        else:
            raw, headers = download(previous, cache / ".insee-next-request",
                                    opener or build_opener(NoRedirect), now, sleep)
            checked_at = now()
            if raw is None:
                entry, status = dict(previous), "not-modified"
            else:
                observed = datetime.fromtimestamp(checked_at, timezone.utc).date()
                insee_records(raw, observed)
                checksum = hashlib.sha256(raw).hexdigest()
                if previous and checksum == previous["sha256"]:
                    observed = date.fromisoformat(previous["observed_on"])
                atomic_write(cache / f"insee-{checksum}.csv", raw)
                entry = {"sha256": checksum, "observed_on": observed.isoformat(),
                         "etag": headers.get("ETag"), "last_modified": headers.get("Last-Modified")}
                status = "unchanged-bytes" if previous and checksum == previous["sha256"] else "downloaded"
            entry["checked_at"] = checked_at
            atomic_write(cache / "insee-cog.json", json.dumps(entry, sort_keys=True).encode("utf-8"))
        return {"status": status, "observed_on": entry["observed_on"], "sha256": entry["sha256"],
                "csv": str(cache / f"insee-{entry['sha256']}.csv")}
