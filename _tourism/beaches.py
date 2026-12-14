"""Replay the pinned Ville d’Antibes workbook and admit only its reviewed public projection."""
from hashlib import sha256
from io import BytesIO
import re
from unicodedata import normalize
from zipfile import BadZipFile, ZipFile

from pipeline import check, text_value

URL = ("https://static.data.gouv.fr/resources/plages-dantibes-juan-les-pins/"
       "20260729-075953/antibes-plages.xlsx")
SHA256 = "c380732ebaf21bf566a754be563bef36cd96321fcde129985b65e7881ea31e73"
LIMIT = 2_000_000


def validate_archive(data):
    check(len(data) <= LIMIT, "Workbook exceeds the compressed size limit")
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            check(len(entries) <= 40 and sum(item.file_size for item in entries) <= LIMIT,
                  "Workbook archive exceeds size limits")
            names = [item.filename for item in entries]
            check(len(names) == len(set(names)), "Workbook has duplicate ZIP entries")
            for name in names:
                check(".." not in name.split("/") and not name.startswith("/")
                      and not any(part in name.casefold() for part in
                                  ("externallinks", "vbaproject", "oleobject", "embeddings")),
                      "Workbook contains an unsupported ZIP entry")
                if name.endswith((".xml", ".rels")):
                    xml = archive.read(name).replace(b"\0", b"").upper()
                    check(b"<!DOCTYPE" not in xml and b"<!ENTITY" not in xml,
                          "XML DTDs and entities are forbidden")
    except BadZipFile as error:
        raise ValueError("Invalid XLSX archive") from error


CATALOGUE = "https://www.data.gouv.fr/datasets/plages-dantibes-juan-les-pins/"
REVISION = "2026-07-29"
OBSERVED = "2026-12-14"
COLUMNS = {"name": "C", "publicStatus": "D", "sector": "I", "access": "L",
           "label": "M", "showers": "O", "toilets": "P"}
NOTES = {"oui": True, "non": False}
SECTORS = {"Antibes": 7, "Juan-les-Pins": 11}


def public_status(value):
    return isinstance(value, str) and " ".join(value.split()).casefold() == "plage publique"


def read_workbook_projection(data, *, expected_hash=SHA256):
    """Read worksheet 1 by the reviewed column positions. Never evaluate formulas."""
    check(len(data) <= LIMIT, "Workbook exceeds size limits")
    check(sha256(data).hexdigest() == expected_hash, "Workbook SHA-256 differs from the reviewed edition")
    validate_archive(data)
    try:
        from openpyxl import load_workbook
    except ImportError as error:
        raise ValueError("Local XLSX replay requires openpyxl") from error

    workbook = load_workbook(BytesIO(data), read_only=True, data_only=False, keep_links=False)
    rows = []
    named = 0
    try:
        sheets = [sheet for sheet in workbook.worksheets
                  if sheet._worksheet_path == "xl/worksheets/sheet1.xml"]
        check(len(sheets) == 1, "Workbook is missing the reviewed sheet1.xml worksheet")
        sheet = sheets[0]
        check(sheet.max_column <= 64 and sheet.max_row <= 120, "Workbook sheet exceeds dimension limits")
        columns = {key: ord(letter) - ord("A") for key, letter in COLUMNS.items()}
        for row in sheet.iter_rows(min_row=2, max_col=16):
            cells = {key: row[index] for key, index in columns.items()}
            if cells["name"].value is None or not str(cells["name"].value).strip():
                continue
            named += 1
            check(cells["publicStatus"].data_type not in ("f", "e"),
                  "Public status contains a formula or error")
            if not public_status(cells["publicStatus"].value):
                continue
            check(all(cell.data_type not in ("f", "e") for cell in cells.values()),
                  "A projected cell contains a formula or error")
            rows.append({key: None if cell.value is None else str(cell.value)
                         for key, cell in cells.items()})
    finally:
        workbook.close()
    return named, rows


def review_rows(projection):
    check(projection["source"] == CATALOGUE and projection["resource"] == URL
          and projection["revision"] == REVISION
          and projection["sha256"] == SHA256 and projection["fields"] == COLUMNS
          and projection["sheet"] == "sheet1.xml", "Unexpected workbook projection provenance")
    rows = projection["rows"]
    check(projection["named_rows"] == 39 and projection["conceded_rows"] == 21
          and len(rows) == 18, "Unexpected reviewed row counts")
    check(all(isinstance(row, dict) and set(row) == set(COLUMNS)
              and all(value is None or isinstance(value, str) for value in row.values())
              and public_status(row["publicStatus"]) for row in rows),
          "Expected only the seven allowlisted source fields from explicitly public rows")
    check({sector: sum(row["sector"] == sector for row in rows) for sector in SECTORS} == SECTORS,
          "Unexpected sector coverage in the reviewed public rows")
    return rows


def verify_workbook(data, projection):
    named, extracted = read_workbook_projection(data)
    review = review_rows(projection)
    key = lambda row: (row["sector"], row["name"])
    check(named == projection["named_rows"] and sorted(extracted, key=key) == sorted(review, key=key),
          "Local workbook does not reproduce the reviewed public projection")


def beach_records(projection):
    """Keep named source entries separate. Their identifiers do not imply unique beaches."""
    rows, result, seen = review_rows(projection), [], set()
    for row in rows:
        name = text_value(row["name"])
        sector = row["sector"]
        ascii_key = normalize("NFKD", f"{sector}-{name}").encode("ascii", "ignore").decode()
        key = re.sub(r"[^a-z0-9]+", "-", ascii_key.lower()).strip("-")
        check(key and key not in seen, "Public source entries have colliding IDs; review before import")
        seen.add(key)
        fields = {"name.fr": name, "sector": sector, "area": "area:insee:06004", "category": "beach"}

        showers = (row["showers"] or "").strip()
        if showers:
            check(re.fullmatch(r"[0-9]{1,2}", showers), "Unreviewed shower count")
            fields["shower_count"] = int(showers)
        toilets = (row["toilets"] or "").strip().casefold()
        if toilets:
            types = {"oui": "listed", "wc chimique": "chemical", "non": "absent"}
            check(toilets in types, "Unreviewed toilet type")
            fields["toilet_type"] = types[toilets]
        for source, field in (("access", "access_listed"), ("label", "access_label")):
            indication = (row[source] or "").strip().casefold()
            if indication:
                check(indication in NOTES, "Unreviewed access or label indication")
                fields[field] = NOTES[indication]

        result.append({"id": f"place:antibes-beaches:{key}", "source": "antibes-beaches",
                       "observed_on": OBSERVED, "updated_on": REVISION,
                       "confidence": "high", "url": CATALOGUE, "fields": fields})
    return result
