"""Reproduce the seasonal station aggregates from the licensed monthly gzip file."""
import calendar
import csv
from decimal import Decimal
import gzip
import hashlib
from pathlib import Path
import sys


def derive(rows, station, month, metric):
    years = {}
    for row in rows:
        number = row["AAAAMM"]
        year, mon = int(number[:4]), int(number[4:])
        if (row["NUM_POSTE"] != station or not 1991 <= year <= 2020 or mon != month
                or row["Q" + metric] != "1" or not row[metric]
                or int(row["NB" + metric]) != calendar.monthrange(year, month)[1]):
            continue
        if year in years:
            raise ValueError(f"Duplicate station observation, {year}/{month}")
        years[year] = Decimal(row[metric])
    if set(years) != set(range(1991, 2021)):
        raise ValueError(f"Incomplete 30-year period, month {month}, metric {metric}")
    return round(sum(years.values()) / 30, 1)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    print("Source SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
    with gzip.open(path, "rt", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file, delimiter=";"))
    for month in (1, 2, 4, 9):
        print(month, *(derive(rows, "06088001", month, metric) for metric in ("TM", "RR")))
    print(11, "06088001 TM", derive(rows, "06088001", 11, "TM"),
          "06004002 RR", derive(rows, "06004002", 11, "RR"))
