"""
Step 1: turn the two DFFH Rental Report spreadsheets into tidy (long) CSVs.

The source workbooks are "wide": one sheet per dwelling type, one row per area,
and a Count/Median column pair for every quarter since 1999. Region names appear
only on the first row of each group, groups end with a "Group Total" row, and
missing values are "-". This script flattens all of that into one row per
(area, dwelling type, quarter).

Outputs
  data/staging/rents_lga.csv     quarterly median rents by local government area
  data/staging/rents_suburb.csv  moving annual median rents by suburb group
"""
from datetime import date
from pathlib import Path

import openpyxl
import pandas as pd

RAW = Path("data/raw")
STAGING = Path("data/staging")
MONTH_END = {"Mar": (3, 31), "Jun": (6, 30), "Sep": (9, 30), "Dec": (12, 31)}
SKIP_AREAS = {"Group Total", "Table Total"}


def quarter_end(label: str) -> date:
    month, year = label.split()
    m, d = MONTH_END[month]
    return date(int(year), m, d)


def to_number(value):
    if value in (None, "-", ""):
        return None
    return float(value)


def parse_workbook(path: Path, geography: str) -> pd.DataFrame:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    records = []
    for ws in wb.worksheets:
        dwelling_type = ws.title.strip()
        rows = list(ws.iter_rows(values_only=True))
        quarters, kinds = rows[1], rows[2]
        # Column index pairs: (count_col, median_col) per quarter.
        pairs = [
            (i, i + 1, quarter_end(quarters[i]))
            for i in range(2, len(quarters) - 1)
            if quarters[i] and kinds[i] == "Count" and kinds[i + 1] == "Median"
        ]
        region = None
        for row in rows[3:]:
            if row[0]:
                region = str(row[0]).strip()
            area = row[1]
            if not area or str(area).strip() in SKIP_AREAS:
                continue
            area = str(area).strip()
            # The LGA file ends with a Metro/Non-Metro/Victoria summary block.
            is_summary = region in {"Table Total", "METRO NON-METRO"}
            for count_col, median_col, q in pairs:
                median = to_number(row[median_col])
                if median is None:
                    continue
                records.append({
                    "geography": geography,
                    "region": region,
                    "area": area,
                    "is_summary": is_summary,
                    "dwelling_type": dwelling_type,
                    "quarter_end": q,
                    "bond_count": to_number(row[count_col]),
                    "median_weekly_rent": median,
                })
    return pd.DataFrame.from_records(records)


def main():
    STAGING.mkdir(parents=True, exist_ok=True)
    lga = parse_workbook(RAW / "rents_lga.xlsx", "lga")
    suburb = parse_workbook(RAW / "rents_suburb.xlsx", "suburb")
    lga.to_csv(STAGING / "rents_lga.csv", index=False)
    suburb.to_csv(STAGING / "rents_suburb.csv", index=False)
    for name, df in [("LGA", lga), ("suburb", suburb)]:
        print(f"{name}: {len(df):,} rows, {df['area'].nunique()} areas, "
              f"{df['dwelling_type'].nunique()} dwelling types, "
              f"{df['quarter_end'].min()} to {df['quarter_end'].max()}")


if __name__ == "__main__":
    main()
