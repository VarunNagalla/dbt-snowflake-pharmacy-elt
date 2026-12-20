# Getting started — a beginner's step-by-step guide

**Project:** Pharmacy Claims ELT with dbt + Snowflake · **Author:** Varun Nagalla

This guide assumes you have never used dbt. Everything uses **synthetic (fake) data**, and it runs on your
laptop with **DuckDB** — no Snowflake account needed.

---

## 1. What does this project do?

A pharmacy benefit plan receives a file of prescription fills every day. Before anyone can answer *"How much
are we spending on diabetes drugs?"* or *"Are members taking their blood-pressure medicine regularly?"*, the raw
file has to be cleaned and modelled. **dbt** does that with SQL files, and tests the result automatically.

```
Step 1  generate_data.py   makes fake members, pharmacies and prescription fills (CSV)
Step 2  load_raw.py        loads the CSVs into a local database file (warehouse.duckdb), schema "raw"
Step 3  dbt build          runs the SQL models in order, takes a snapshot, and runs 28 data tests
Step 4  render_charts.py   draws the lineage diagram and the dashboard image
```

| Word | Plain meaning |
|---|---|
| **ELT** | Extract and Load the raw data first, then Transform it inside the database |
| **dbt model** | One `.sql` file containing a `SELECT`; dbt turns it into a view or table |
| **ref()** | How one model points to another; dbt uses it to work out the run order (the lineage) |
| **Test** | A query that should return zero rows; any row returned is a failure |
| **Snapshot** | Keeps history: when a member changes plan, the old row is closed and a new one opened (SCD Type 2) |
| **Incremental** | On later runs only new rows are processed instead of rebuilding the whole table |
| **PDC** | Proportion of Days Covered — how many days a member had medicine on hand; 80%+ counts as adherent |
| **PMPM** | Cost per member per month |

## 2. Install the tools (one time)

1. **Python 3.10+** — https://www.python.org/downloads/ (Windows: tick "Add Python to PATH").
2. **Git** — https://git-scm.com/downloads
3. Optional: **DBeaver** (free) to open `warehouse.duckdb` and browse the tables.

## 3. Clone the project

```bash
git clone https://github.com/VarunNagalla/dbt-snowflake-pharmacy-elt.git
cd dbt-snowflake-pharmacy-elt
```

## 4. Install the packages (this installs dbt too)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
dbt --version                    # should list the "duckdb" plugin
```

## 5. Get the data

```bash
python generate/generate_data.py
python scripts/load_raw.py
```

You now have `warehouse.duckdb` with three raw tables.

## 6. Run dbt

```bash
dbt build --profiles-dir .
```

`--profiles-dir .` tells dbt to use the `profiles.yml` in this folder (which points at `warehouse.duckdb`).
The last line should say `Done. PASS=38 ... ERROR=0`. Run it a second time: the fact table now loads
**incrementally** (0 new rows) and everything still passes.

Useful variations:

```bash
dbt run --profiles-dir . --select stg_fills          # just one model
dbt test --profiles-dir . --select fct_pharmacy_fills  # just that model's tests
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .   # documentation website
```

## 7. Look at the results

Open `warehouse.duckdb` in DBeaver, or in Python:

```bash
python -c "import duckdb; print(duckdb.connect('warehouse.duckdb').sql('select * from marts.mart_monthly_drug_spend order by fill_month limit 10'))"
```

Then draw the charts:

```bash
python scripts/render_charts.py      # assets/dbt_lineage.png and assets/pharmacy_dashboard.png
```

## 8. See a test catch a problem

Open `models/staging/stg_fills.sql` and delete the line `where rn = 1` (the de-duplication). Run
`dbt build --profiles-dir .` again: the `unique_stg_fills_fill_id` test fails because the raw feed contains
re-sent fills. Put the line back and it passes. That is exactly how tests protect the reports.

## 9. Moving to Snowflake (optional)

Run `snowflake/01_setup_and_load.sql` in a Snowflake worksheet, set `SNOWFLAKE_ACCOUNT` and `SNOWFLAKE_USER`
environment variables, then `dbt build --profiles-dir . --target snowflake`. Same models, different database.

## 10. Common problems

| Problem | Fix |
|---|---|
| `dbt: command not found` | Activate the virtual environment, then `pip install -r requirements.txt` |
| `Could not find profile named 'pharmacy_elt'` | Add `--profiles-dir .` to the dbt command |
| `Table with name fills does not exist` | Run `python scripts/load_raw.py` before `dbt build` |
| `database is locked` | Close DBeaver (or any tool) that has `warehouse.duckdb` open |
