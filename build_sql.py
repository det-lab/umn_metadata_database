"""Build metadata_db.sql (schema + data) from the input CSV/XLSX files.

Usage: python3 build_sql.py <input_dir> <schema.sql> <out.sql>

<input_dir> must contain exactly one file matching each of:
  *source_config.csv  *shield_config.csv  *trigger_config.csv  *run_context.csv
  *metadata.csv  *cleaned_Run76.xlsx  *run68_with_trigger.xlsx
No database driver needed: the output is plain SQL for `psql -f`.
"""
import csv, glob, json, os, re, sys
import pandas as pd

# Load command-line paths and locate the input files.
up, schema_path, out_path = sys.argv[1:4]

# Find exactly one input file matching the supplied filename pattern.
def f(pattern):
    hits = glob.glob(os.path.join(up, pattern))
    assert len(hits) == 1, (pattern, hits)
    return hits[0]

# Convert Python values into safely escaped PostgreSQL SQL literals.
def lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"

# Convert text containing valid JSON into a PostgreSQL jsonb literal.
def jlit(text):
    if text is None or text.strip() == "":
        return "NULL"
    return lit(json.dumps(json.loads(text), ensure_ascii=False)) + "::jsonb"

# Strip blank or surrounding whitespace from CSV values and return None when empty.
def nn(s):
    """CSV text -> None when blank, else stripped."""
    if s is None:
        return None
    s = s.strip()
    return s or None

# Read CSV rows while handling BOM characters and skipinitialspace formatting.
def read_csv(path):
    # skipinitialspace: source_config.csv has `, "{...}"` (space before the quoted JSON) on some rows
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [r for r in csv.DictReader(fh, skipinitialspace=True) if any((v or "").strip() for v in r.values())]

# Remove text appended after a diary marker and return clean setup text.
def clean_setup(text):
    """Remove any diary text appended after '|| DIARY:' and trim."""
    return re.sub(r"\s*\|\|\s*DIARY:.*$", "", text or "", flags=re.S).strip()

out = []

# ---------- reference tables ----------

# Load source configuration records and begin the SQL transaction.
src = read_csv(f("*source_config.csv"))
out.append("BEGIN;")

# Insert each source configuration into the source_config table.
for r in src:
    out.append(
        "INSERT INTO source_config (source_config_id, source, x, y, description, configuration) VALUES (%s, %s, %s, %s, %s, %s);"
        % (int(r["source_config_id"]), lit(nn(r["source"])),
           lit(float(r["x"])) if nn(r["x"]) else "NULL",
           lit(float(r["y"])) if nn(r["y"]) else "NULL",
           lit(nn(r["description"])), jlit(r["configuration"])))

# Load and insert shield configuration records.
for r in read_csv(f("*shield_config.csv")):
    out.append(
        "INSERT INTO shield_config (shield_config_id, configuration, description) VALUES (%s, %s, %s);"
        % (int(r["shield_config_id"]), jlit(r["configuration"]), lit(nn(r["description"]))))

# Load and insert trigger configuration records.
for r in read_csv(f("*trigger_config.csv")):
    out.append(
        "INSERT INTO trigger_config (trigger_config_id, configuration, description, wiring_scheme) VALUES (%s, %s, %s, %s);"
        % (int(r["trigger_config_id"]), jlit(r["configuration"]), lit(nn(r["description"])), jlit(r["wiring_scheme"])))

# Load run context records and convert image links into SQL text arrays.
for r in read_csv(f("*run_context.csv")):
    links = json.loads(r["image_links"] or "[]")
    arr = "ARRAY[%s]::text[]" % ", ".join(lit(x) for x in links) if links else "'{}'::text[]"
    out.append(
        "INSERT INTO run_context (run_number, run_summary, image_links) VALUES (%s, %s, %s);"
        % (int(r["run_number"]), lit(nn(r["run_summary"])), arr))

# ---------- metadata ----------

# Load metadata and verify that the setup column is available.
meta = pd.read_csv(f("*metadata.csv"), dtype=str, keep_default_na=False,
                   encoding="utf-8-sig")          # utf-8-sig: tolerate a BOM written by Excel
meta.columns = [c.strip() for c in meta.columns]
assert "setup" in meta.columns, ("metadata.csv has no 'setup' column", list(meta.columns))

# Load and prepare Excel sheets for matching metadata rows to run configuration records.
x76 = pd.read_excel(f("*cleaned_Run76.xlsx"), dtype=str)
x68 = pd.read_excel(f("*run68_with_trigger.xlsx"), dtype=str)
x68.columns = [c.strip() for c in x68.columns]
x68 = x68.rename(columns={x68.columns[0]: "series"})
x76 = x76.rename(columns={"data type": "data_type"})
x68 = x68.rename(columns={"data type": "data_type"})

# Normalize workbook fields used to match source, shielding, and trigger values.
for x in (x76, x68):
    for c in ("data_type", "type", "trigger"):
        x[c] = x[c].str.strip()
x76 = x76.set_index("series"); x68 = x68.set_index("series")
assert x76.index.is_unique and x68.index.is_unique
assert x76["run"].eq("76").all() and x68["run number"].eq("68").all()

# Map source labels to primary and secondary source configuration IDs.
# data type -> (primary source id, extra secondary ids)
# source ids: 1 PuBe(paraffin) 2 PuBe(no paraffin) 3 Na-22 4 Ba-133 5 bkg 6 Am-241(inside cryostat)
SOURCE = {
    "PuBe": (1, []), "PuBe no paraffin": (2, []),
    "PuBe noPb": (1, []), "PuBe nolead": (1, []),
    "Na-22": (3, []), "Ba": (4, []), "bg": (5, []), "bkg": (5, []),
    "PuBe,Na-22": (1, [3]),   # first-listed = primary, other listed source goes in the secondary array
    "bg/PuBe": (5, [1]),
}
NO_LEAD = {"PuBe noPb", "PuBe nolead"}
NAI_ONLY_TRIGGERS = {"NaI", "NaI 2/2"}

# Track selected configuration combinations and setup field usage for summary output.
stats = {"source": {}, "shield": {}, "trigger": {}, "setup": {"with": 0, "without": 0}}

# Increment a summary counter for one configuration category and value.
def bump(k, v):
    stats[k][v] = stats[k].get(v, 0) + 1

# Define metadata insert columns and initialize storage for formatted SQL rows.
cols = ("series, run_number, primary_source_config_id, secondary_source_config_id, shield_config_id, "
        "trigger_config_id, duration_min, number_of_files, trigger, bias, notes, timestamp, "
        "num_physics_triggers, num_random_triggers, num_unknown_triggers, run_diary, setup")
rows = []

# Resolve configuration IDs for each metadata row and format it as an SQL value.
for r in meta.to_dict("records"):
    s, run = r["series"], r["run_number"]
    if run == "76":
        x = x76.loc[s]
        assert x["data_type"] == "PuBe"
        prim, extra, shield, trig = 1, [], 1, 1
    elif run == "68":
        x = x68.loc[s]
        dt = x["data_type"] if isinstance(x["data_type"], str) else None
        prim, extra = SOURCE[dt] if dt else (None, [])
        shield = 3 if dt in NO_LEAD else 2
        nai_only = x["type"] == "NaI only" or x["trigger"] in NAI_ONLY_TRIGGERS
        trig = 3 if nai_only else 2
    else:
        raise ValueError(run)
    sec = sorted(set(extra + [6]))
    bump("source", (prim, tuple(sec))); bump("shield", (run, shield)); bump("trigger", (run, trig))

# Format text and integer fields as SQL literals or SQL NULL values.
    def txt(c):
        v = r[c]
        return lit(v.strip()) if v.strip() != "" else "NULL"

    def num(c):
        v = r[c].strip()
        return str(int(v)) if v != "" else "NULL"

    ts = r["timestamp"].strip()
    setup_txt = clean_setup(r["setup"])
    stats["setup"]["with" if setup_txt else "without"] += 1
    rows.append("(%s, %s, %s, ARRAY[%s], %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)" % (
        lit(s), int(run), lit(prim) if prim is not None else "NULL",
        ", ".join(map(str, sec)), shield, trig,
        num("duration(min)"), num("number_of_files"), txt("trigger"), txt("Bias"), txt("Notes"),
        lit(ts) + "::timestamp" if ts else "NULL",
        num("num_physics_triggers"), num("num_random_triggers"), num("num_unknown_triggers"), txt("run_diary"),
        lit(setup_txt) if setup_txt else "NULL"))

# Insert formatted metadata rows in batches and complete the SQL transaction.
for i in range(0, len(rows), 500):
    out.append("INSERT INTO metadata (%s) VALUES\n%s;" % (cols, ",\n".join(rows[i:i + 500])))
out.append("COMMIT;")

# Combine the database schema with the generated data and write the output SQL file.
with open(schema_path) as fh:
    schema = fh.read()
with open(out_path, "w") as fh:
    fh.write(schema + "\n-- ---------------- data ----------------\n" + "\n".join(out) + "\n")

# Print the number of generated rows and summary statistics for selected configurations.
print("rows:", len(rows))
for k, v in stats.items():
    print(k, dict(sorted(v.items(), key=lambda kv: str(kv[0]))))
