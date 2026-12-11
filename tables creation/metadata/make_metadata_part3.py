"""
Metadata table, part 3: add a `setup` column.

For every metadata row, take the calendar date of its `timestamp` (time of day is
ignored) and look up that date in setup_68_76.csv. If every setup entry logged on
that date carries the same setup, that setup is written to the new `setup`
column. If the entries disagree, or the date has no setup at all, `setup` is left
NULL (blank); it is never guessed.

About the setup text
    Many entries in the setup file look like
        <setup description> || DIARY: <diary text that was appended>
    or, when no setup was found for that entry,
        || DIARY: <diary text>
    The text after "|| DIARY:" is diary commentary, not part of the setup, and it
    differs from entry to entry. By default it is removed before comparing, and the
    setup is the part before it (an entry with nothing before it has no setup).
    Pass --strict-full-text to compare and store the whole string instead.

Rules
    * series stays the primary key. Rows and values are kept exactly as they were;
      `setup` is appended as the last column.
    * Blank setups never count as "a different setup": a date is consistent when all
      of its non-blank setups are identical. (With the default rule no date in the
      current data mixes blank and non-blank entries, so this does not change
      anything; it is reported anyway.)
    * Matching is on date only, but the run_number in the setup file is checked
      against the metadata row and a warning count is printed.

Usage
    python3 -I make_metadata_part3.py METADATA_CSV SETUP_CSV OUT_CSV [--strict-full-text]
"""
# Standard library imports
import csv
import re
import sys
from collections import defaultdict

# Name of the column this part adds
NEW_COLUMN = "setup"
# Matches the "|| DIARY:" marker that starts the appended diary text
DIARY_MARKER = re.compile(r"\s*\|\|\s*DIARY:")


# Read a CSV and return its header and rows
def read_csv(path):
    # utf-8-sig drops the byte-order mark the setup file starts with.
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        return reader.fieldnames, list(reader)


# Return the setup text, with or without the diary part
def setup_part(text, strict_full_text):
    # Strict mode keeps the whole string
    if strict_full_text:
        return text
    # Default: keep only the text before the diary marker
    return DIARY_MARKER.split(text, maxsplit=1)[0].strip()


# Add the setup column and write the output
def main(metadata_path, setup_path, out_path, strict_full_text=False):
    # Load the metadata and make sure setup isn't already there
    fields, rows = read_csv(metadata_path)
    if NEW_COLUMN in fields:
        raise ValueError(f"{metadata_path} already has a {NEW_COLUMN} column")

    # Group the setup file by date
    _, setup_rows = read_csv(setup_path)
    by_date = defaultdict(set)         # date -> set of distinct non-blank setups
    runs_by_date = defaultdict(set)    # date -> run numbers seen in the setup file
    for r in setup_rows:
        runs_by_date[r["date"]].add(r["run_number"])
        value = setup_part(r["setup"], strict_full_text)
        if value != "":
            by_date[r["date"]].add(value)

    # Decide, for each date, whether its setup can be used
    status = {}  # date -> "ok" | "none" | "conflict" | "missing"
    series_dates = {r["timestamp"][:10] for r in rows}
    for d in series_dates:
        if d not in runs_by_date:
            status[d] = "missing"
        elif len(by_date[d]) == 1:
            status[d] = "ok"
        elif len(by_date[d]) == 0:
            status[d] = "none"
        else:
            status[d] = "conflict"

    # Fill in setup for each row, and count run number mismatches
    filled = 0
    run_warn = 0
    for r in rows:
        d = r["timestamp"][:10]
        if status[d] == "ok":
            r[NEW_COLUMN] = next(iter(by_date[d]))
            filled += 1
        else:
            r[NEW_COLUMN] = ""
        if d in runs_by_date and r["run_number"] not in runs_by_date[d]:
            run_warn += 1

    # Write the output with setup as the last column
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields + [NEW_COLUMN])
        w.writeheader()
        w.writerows(rows)

    # Print a summary to sanity-check the counts
    def dates_with(kind):
        return sorted(d for d, s in status.items() if s == kind)

    rows_for = lambda ds: sum(1 for r in rows if r["timestamp"][:10] in ds)
    print(f"mode: {'strict full text' if strict_full_text else 'setup text before || DIARY:'}")
    print(f"metadata rows: {len(rows)} on {len(series_dates)} distinct dates")
    print(f"setup filled:  {filled} rows on {len(dates_with('ok'))} dates")
    for kind, label in (("none", "date has no setup in the setup file"),
                        ("conflict", "setups differ within the date"),
                        ("missing", "date not in the setup file")):
        ds = dates_with(kind)
        print(f"left blank, {label}: {rows_for(set(ds))} rows on {len(ds)} dates {ds}")
    print(f"rows whose run_number differs from the setup file on that date: {run_warn}")
    print(f"output: {out_path}")


# Takes 3 paths, plus an optional --strict-full-text flag
if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--strict-full-text"]
    if len(args) != 3:
        sys.exit(__doc__)
    main(*args, strict_full_text="--strict-full-text" in sys.argv[1:])
