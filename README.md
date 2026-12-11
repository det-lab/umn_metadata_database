# UMN Runs Metadata Database

A PostgreSQL database of metadata for UMN experiment runs (Run 68 and Run 76).

> **Look at [Metadata_Database_Documentation.md](Metadata_Database_Documentation.md) for a detailed explanation of the database**: the schema, where each column comes from, assumptions, limitations, and planned improvements.

## Requirements

- PostgreSQL 14 or newer (including the `psql` client)
- Python 3 and the packages in `requirements.txt`, only needed to rebuild `metadata_db.sql` or run the table creation scripts. Loading the database needs no Python.

## Load the database

Create an empty database, then run `metadata_db.sql` with `psql`:

```bash
createdb metadata_db
psql -d metadata_db -f metadata_db.sql
```

If you need to pass a host or user:

```bash
psql -h localhost -U <user> -d metadata_db -f metadata_db.sql
```

Check that it worked:

```bash
psql -d metadata_db -c "\dt"
```

> **Note:** `metadata_db.sql` drops and recreates the tables, so running it again resets the database.

## Rebuild `metadata_db.sql`

The `input_files` folder has all the files needed to build the SQL.

```bash
pip install -r requirements.txt
python3 build_sql.py <input_dir> <schema.sql> <out.sql>
```

For example:

```bash
python3 build_sql.py input_files schema.sql metadata_db.sql
```

| Argument       | Description                                            |
| -------------- | ------------------------------------------------------ |
| `<input_dir>`  | Folder with the input files (see below)                |
| `<schema.sql>` | The schema (table definitions)                         |
| `<out.sql>`    | The SQL file to write: the schema followed by the data |

`<input_dir>` must contain exactly one file matching each of these:

- `*source_config.csv`
- `*shield_config.csv`
- `*trigger_config.csv`
- `*run_context.csv`
- `*metadata.csv`
- `*cleaned_Run76.xlsx`
- `*run68_with_trigger.xlsx`

`build_sql.py` needs no database driver. It writes plain SQL that you load with `psql -f`, and prints the number of rows it generated.

## Tables creation

The `tables creation` folder has the extraction code and the manually written JSON files for each table in the database. Also look at `note.txt` in each table's folder.
