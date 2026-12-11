"""
Metadata table, part 1.

Builds metadata_part1.csv with the full METADATA schema. Part 1 fills:
    series, run_number, duration(min), trigger, Bias, Notes, timestamp
Everything else is left blank for later parts (number_of_files is blank too).

Sources
    * uploaded_files.txt           -> series (the part before "_F####" in each file name)
    * cleaned Run 68 excel sheet   -> run_number ("run number"), duration, bias, notes, trigger, date/time
    * cleaned Run 76 excel sheet   -> run_number ("run"), duration [min], HV (as Bias), notes, trigger, date/time

Rules
    * One row per unique series. Series found in the txt but in neither workbook
      get only the series filled; series found only in a excel sheet are added.
    * "notes" only, never "notes2" / "notes 2".
    * Values are copied raw (no stripping, no type conversion).
    * Blank Excel cells stay blank.

Usage
    python3 -I make_metadata_part1.py FILES_TXT RUN68_XLSX RUN76_XLSX OUT_CSV
"""

# Standard library imports
import csv
import re
import sys
from datetime import datetime

# Reads the .xlsx files
import openpyxl

# Output columns, in order. Part 1 fills only some of them (added setup column in later files)
COLUMNS = [
    "series",
    "run_number",
    "source_config_id",
    "shield_config_id",
    "trigger_config_id",
    "duration(min)",
    "number_of_files",
    "trigger",
    "Bias",
    "Notes",
    "timestamp",
    "num_physics_triggers",
    "num_random_triggers",
    "num_unknown_triggers",
    "run_diary",
]

# Matches names like 20230412_1530_F0007 and captures the series part
SERIES_RE = re.compile(r"^(\d{8}_\d{4})_F\d+$")

# Excel header -> output column, for Run 68
RUN68_MAP = {
    "run number": "run_number",
    "duration": "duration(min)",
    "trigger": "trigger",
    "bias": "Bias",
    "notes": "Notes",
    "date/time": "timestamp",
}
# Same mapping for Run 76 (its headers are named differently)
RUN76_MAP = {
    "run": "run_number",
    "duration [min]": "duration(min)",
    "trigger": "trigger",
    "hv": "Bias",
    "notes": "Notes",
    "date/time": "timestamp",
}


def series_from_txt(path):
    # Collect unique series from the file list
    found = set()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            # Skip blank lines
            line = line.strip()
            if not line:
                continue
            # Fail on any line that isn't a series name
            m = SERIES_RE.match(line)
            if not m:
                raise ValueError(f"Unexpected line in {path}: {line!r}")
            # Keep only the series part
            found.add(m.group(1))
    return found


def read_workbook(path, colmap):
    """Return {series: {metadata_column: raw_value}} from the first sheet."""
    # Open the first sheet
    ws = openpyxl.load_workbook(path, data_only=True).active
    rows = ws.iter_rows(values_only=True)
    header = next(rows)

    # Find which column holds the series and each mapped field
    series_idx = None
    idx = {}
    for i, h in enumerate(header):
        # Normalize the header so it matches the map keys
        key = str(h).strip().lower() if h is not None else ""
        if key == "series" or (i == 0 and key == ""):
            series_idx = i
        elif key in colmap:
            idx[colmap[key]] = i
    # Stop if the sheet isn't laid out as expected
    if series_idx is None:
        raise ValueError(f"No series column found in {path}")
    missing = set(colmap.values()) - set(idx)
    if missing:
        raise ValueError(f"{path}: missing columns for {sorted(missing)}")

    # Read each row into a dict keyed by series
    out = {}
    for r in rows:
        s = r[series_idx]
        # Skip empty rows
        if s is None or str(s).strip() == "":
            continue
        s = str(s).strip()
        # A repeated series would overwrite data, so fail
        if s in out:
            raise ValueError(f"Duplicate series {s} in {path}")
        out[s] = {col: r[i] for col, i in idx.items()}
    return out


def fmt(value):
    # Empty cells stay blank
    if value is None:
        return ""
    # Write dates in a fixed format
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return value


def main(txt_path, run68_path, run76_path, out_path):
    # Load the three inputs
    txt_series = series_from_txt(txt_path)
    run68 = read_workbook(run68_path, RUN68_MAP)
    run76 = read_workbook(run76_path, RUN76_MAP)

    # A series should be in only one workbook
    overlap = set(run68) & set(run76)
    if overlap:
        raise ValueError(f"Series present in both workbooks: {sorted(overlap)[:5]}")
    # Combine both workbooks
    excel = {**run68, **run76}

    # All series from txt and Excel, sorted
    all_series = sorted(txt_series | set(excel))

    # Write the CSV, one row per series
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        for s in all_series:
            # Excel data for this series (none if it's only in the txt)
            rec = excel.get(s, {})
            row = {c: "" for c in COLUMNS}
            row["series"] = s
            for col, val in rec.items():
                row[col] = fmt(val)
            w.writerow([row[c] for c in COLUMNS])

    # Print a summary to sanity-check the counts
    only_txt = txt_series - set(excel)
    only_excel = set(excel) - txt_series
    print(f"rows written:                 {len(all_series)}")
    print(f"  series in txt:              {len(txt_series)}")
    print(f"  Run 68 workbook:            {len(run68)}")
    print(f"  Run 76 workbook:            {len(run76)}")
    print(f"  in txt, not in any Excel:   {len(only_txt)}  (left empty except series)")
    print(f"  in Excel, not in txt:       {len(only_excel)}  (added, number_of_files blank)")
    print(f"output: {out_path}")


# Expects exactly 4 arguments, otherwise print the usage
if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
