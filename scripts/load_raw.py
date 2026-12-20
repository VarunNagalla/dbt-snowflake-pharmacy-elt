"""Load data/raw/*.csv into the RAW schema of the local DuckDB warehouse (the role Snowflake COPY INTO plays in prod).

    python scripts/load_raw.py
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    con = duckdb.connect(str(ROOT / "warehouse.duckdb"))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for name in ["members", "pharmacies", "fills"]:
        path = (ROOT / "data/raw" / f"{name}.csv").as_posix()
        con.execute(f"CREATE OR REPLACE TABLE raw.{name} AS SELECT * FROM read_csv_auto('{path}', all_varchar = true)")
        n = con.execute(f"SELECT COUNT(*) FROM raw.{name}").fetchone()[0]
        print(f"raw.{name}: {n:,} rows")
    con.close()
