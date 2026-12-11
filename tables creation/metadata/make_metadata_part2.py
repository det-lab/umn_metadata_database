"""
Metadata table, part 2.

Takes metadata_part1.csv and fills in:
    number_of_files       <- series_file_counts.csv        ("number of files")
    num_physics_triggers  <- trigger_type_by_series.csv    (trigger_type == "Physics")
    num_unknown_triggers  <- trigger_type_by_series.csv    (trigger_type == "Unknown")
    run_diary             <- run_dairy_68.csv + run_dairy_76.csv

Rules
    * series is the primary key. Rows are never added or removed; row order and
      every part 1 value are kept exactly as they were.
    * num_random_triggers stays NULL (blank) for every row. There are no Random
      rows in the trigger file and "no data" is not the same as 0.
    * A series with no matching row in a lookup file keeps NULL (blank) for that
      column, never 0. The same goes for a series that has a Physics row but no
      Unknown row (or the other way round).
    * Diary entries are matched to a series by building the series ID from the
      entry's date and time:   2022-02-28 + 12:30  ->  07220228_1230
      Matching is an exact string match against metadata_part1.csv's series column.
    * Several entries for one series are joined, in file order, into one line with
      the separator " new entry: " between them. Entry text is copied as-is.
    * Diary entries that match no series are written to a separate CSV.

Usage
    python3 -I make_metadata_part2.py PART1_CSV FILE_COUNTS_CSV TRIGGER_CSV \
        DIARY68_CSV DIARY76_CSV OUT_METADATA_CSV OUT_UNMATCHED_CSV
"""
# Standard library imports
import csv
import sys
from collections import defaultdict

# Text placed between multiple diary entries of one series
ENTRY_SEPARATOR = " new entry: "
# trigger_type in the trigger file -> output column
TRIGGER_COLUMNS = {
    "Physics": "num_physics_triggers",
    "Unknown": "num_unknown_triggers",
}


# Read a CSV and return its header and rows
def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return reader.fieldnames, list(reader)


# series -> number of files
def load_file_counts(path):
    _, rows = read_csv(path)
    counts = {}
    for r in rows:
        s = r["series"].strip()
        # A repeated series would be ambiguous, so fail
        if s in counts:
            raise ValueError(f"Duplicate series {s} in {path}")
        counts[s] = int(r["number of files"])
    return counts


# series -> {trigger_type: count}
def load_trigger_counts(path):
    _, rows = read_csv(path)
    out = defaultdict(dict)
    for r in rows:
        s, t = r["series"].strip(), r["trigger_type"].strip()
        # Only Physics and Unknown are expected
        if t not in TRIGGER_COLUMNS:
            raise ValueError(f"Unexpected trigger_type {t!r} for {s} in {path}")
        # Same series and type twice would be ambiguous, so fail
        if t in out[s]:
            raise ValueError(f"Duplicate ({s}, {t}) in {path}")
        out[s][t] = int(r["count"])
    return out


# Build a series ID from a diary date and time
def diary_series_id(date, time):
    """2022-02-28 + 12:30 -> 07220228_1230"""
    yy, mm, dd = date[2:4], date[5:7], date[8:10]
    hh, mi = time[0:2], time[3:5]
    return f"07{yy}{mm}{dd}_{hh}{mi}"


# Fill the part 2 columns and write the outputs
def main(part1, counts_path, trig_path, diary68, diary76, out_path, unmatched_path):
    # Load part 1 and index its rows by series
    fieldnames, rows = read_csv(part1)
    by_series = {r["series"]: r for r in rows}
    if len(by_series) != len(rows):
        raise ValueError("part 1 has duplicate series")

    # These columns must be empty in part 1 so nothing is overwritten
    for col in ("number_of_files", "num_physics_triggers", "num_random_triggers",
                "num_unknown_triggers", "run_diary"):
        if any(r[col] != "" for r in rows):
            raise ValueError(f"part 1 already has values in {col}")

    # number_of_files
    counts = load_file_counts(counts_path)
    # Every series in the counts file must exist in part 1
    stray = set(counts) - set(by_series)
    if stray:
        raise ValueError(f"{len(stray)} series in file counts not in part 1, e.g. {sorted(stray)[:3]}")
    # Fill in the counts
    for s, n in counts.items():
        by_series[s]["number_of_files"] = n

    # Trigger counts (num_random_triggers stays blank)
    trig = load_trigger_counts(trig_path)
    # Every series in the trigger file must exist in part 1
    stray = set(trig) - set(by_series)
    if stray:
        raise ValueError(f"{len(stray)} series in trigger file not in part 1, e.g. {sorted(stray)[:3]}")
    # Fill only the types a series actually has
    for s, d in trig.items():
        for ttype, col in TRIGGER_COLUMNS.items():
            if ttype in d:
                by_series[s][col] = d[ttype]

    # Run diary: match each entry to a series by its date and time
    entries = defaultdict(list)
    unmatched = []
    run_mismatch = 0
    diary_total = 0
    diary_fields = None
    for path in (diary68, diary76):
        diary_fields, drows = read_csv(path)
        for r in drows:
            diary_total += 1
            # Build the series ID for this entry
            sid = diary_series_id(r["date"], r["time"])
            if sid in by_series:
                # Just count run number mismatches, don't change anything
                if r["run_number"] != by_series[sid]["run_number"]:
                    run_mismatch += 1
                entries[sid].append(r["run_diary"])
            # No matching series, so keep it for the unmatched file
            else:
                unmatched.append(r)
    # Join multiple entries for the same series
    for sid, texts in entries.items():
        by_series[sid]["run_diary"] = ENTRY_SEPARATOR.join(texts)

    # Write the updated metadata CSV
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    # Write diary entries that matched no series
    with open(unmatched_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=diary_fields)
        w.writeheader()
        w.writerows(unmatched)

    # Print a summary to sanity-check the counts
    n = len(rows)
    def filled(col):
        return sum(1 for r in rows if r[col] != "")
    print(f"rows: {n}")
    print(f"number_of_files filled:      {filled('number_of_files')}")
    print(f"num_physics_triggers filled: {filled('num_physics_triggers')}")
    print(f"num_unknown_triggers filled: {filled('num_unknown_triggers')}")
    print(f"num_random_triggers filled:  {filled('num_random_triggers')}  (left NULL on purpose)")
    print(f"run_diary filled:            {filled('run_diary')} series "
          f"({sum(len(v) for v in entries.values())} of {diary_total} diary entries)")
    print(f"diary entries with no matching series: {len(unmatched)}")
    print(f"matched entries whose run_number differs from part 1: {run_mismatch}")
    print(f"outputs: {out_path}, {unmatched_path}")


# Expects exactly 7 arguments, otherwise print the usage
if __name__ == "__main__":
    if len(sys.argv) != 8:
        sys.exit(__doc__)
    main(*sys.argv[1:])
