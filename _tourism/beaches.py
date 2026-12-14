"""Import the pinned Ville d'Antibes workbook using a reviewed header and value map."""
from hashlib import sha256
from io import BytesIO
import re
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


def workbook_rows(data, mapping, *, expected_hash=SHA256, expected_rows=39):
    check(sha256(data).hexdigest() == expected_hash, "Workbook SHA-256 differs from the reviewed edition")
    validate_archive(data)
    try:
        from openpyxl import load_workbook
    except ImportError as error:
        raise ValueError("Local XLSX import requires openpyxl") from error

    columns = mapping["columns"]
    check(set(columns) == {"name.fr", "sector", "management", "toilets", "showers"}
          and len(set(columns.values())) == len(columns), "Expected five distinct reviewed column headings")
    check(type(mapping["header_row"]) is int and 1 <= mapping["header_row"] <= 10,
          "Invalid header row")
    public = mapping["public_values"]
    facilities = mapping["facility_values"]
    check(public and all(isinstance(value, str) and value.strip() for value in public),
          "Review the exact source tokens for public beaches")
    check(facilities["present"] and facilities["absent"]
          and not set(facilities["present"]) & set(facilities["absent"])
          and all(isinstance(value, str) and value.strip()
                  for values in facilities.values() for value in values), "Review distinct facility tokens")
    workbook = load_workbook(BytesIO(data), read_only=True, data_only=False, keep_links=False)
    result = []
    try:
        sheet = workbook[mapping["sheet"]]
        check(sheet.max_column <= 64 and sheet.max_row <= 120, "Workbook sheet exceeds dimension limits")
        iterator = sheet.iter_rows(min_row=mapping["header_row"])
        header = [cell.value for cell in next(iterator)]
        check(all(header.count(value) == 1 for value in columns.values()), "Reviewed headers are missing or repeated")
        indices = {key: header.index(name) for key, name in columns.items()}
        count = 0
        ids = set()
        for row in iterator:
            if not any(cell.value is not None and str(cell.value).strip() for cell in row):
                continue
            count += 1
            cells = {key: row[index] for key, index in indices.items()}
            check(all(cell.data_type not in ("f", "e") for cell in cells.values()),
                  "A reviewed column contains a formula or cell error")
            values = {key: "" if cell.value is None else str(cell.value).strip() for key, cell in cells.items()}
            if values["management"] not in public:
                continue
            name = text_value(values["name.fr"])
            sector = text_value(values["sector"])
            key = mapping["ids"].get(sector, {}).get(name, "")
            check(re.fullmatch(r"[a-z0-9][a-z0-9-]*", key) and key not in ids,
                  "Each public beach needs a unique reviewed stable ID")
            ids.add(key)
            fields = {"name.fr": name, "sector": sector, "area": "area:insee:06004", "category": "beach"}
            for field in ("toilets", "showers"):
                value = values[field]
                if value:
                    check(value in facilities["present"] or value in facilities["absent"],
                          "Unreviewed facility token in a public row")
                    fields[field] = value in facilities["present"]
            result.append({"id": f"place:antibes-beaches:{key}", "source": "antibes-beaches",
                           "observed_on": "2026-12-14", "updated_on": "2026-07-29",
                           "confidence": "high", "url": URL, "fields": fields})
        check(count == expected_rows, "Non-empty row count differs from reviewed workbook")
        check(result, "No public rows matched the reviewed value map")
    finally:
        workbook.close()
    return result
