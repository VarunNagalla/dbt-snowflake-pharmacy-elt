# Pharmacy Claims ELT — dbt + Snowflake

**Author:** Varun Nagalla · Data Analyst | Data Engineer · Greater Chicago Area · [LinkedIn](https://www.linkedin.com/in/varunnagalla007)

[![CI](https://github.com/VarunNagalla/dbt-snowflake-pharmacy-elt/actions/workflows/ci.yml/badge.svg)](https://github.com/VarunNagalla/dbt-snowflake-pharmacy-elt/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![dbt](https://img.shields.io/badge/dbt-models%20%7C%20tests%20%7C%20snapshots-FF694B?logo=dbt&logoColor=white)
![Snowflake](https://img.shields.io/badge/Snowflake-target-29B5E8?logo=snowflake&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-local%20dev-FFF000?logo=duckdb&logoColor=black)
![Data](https://img.shields.io/badge/data-100%25%20synthetic-blueviolet)

An **ELT pipeline in dbt** for pharmacy-benefit claims: raw prescription fills are cleaned in staging models,
modelled into a star schema, and summarised into reporting marts for **drug spend, generic dispensing rate,
PMPM cost and medication adherence (PDC)**. **28 data tests** run on every build, members are tracked with an
**SCD Type 2 snapshot**, and the fact table loads **incrementally**. It runs locally on DuckDB with no account;
the same project targets **Snowflake** in production.

> **New here?** Follow [GETTING_STARTED.md](GETTING_STARTED.md): install, clone, generate the data, run dbt.

> **All data is synthetic** — fictional members, pharmacies and NDC-style codes. Drug names are common generic
> names used only as labels. No real PHI, employer or client data. Figures below are outputs of the generator.

## Lineage

![dbt lineage](assets/dbt_lineage.png)

## Results (synthetic, 2025)

![Pharmacy benefit analytics](assets/pharmacy_dashboard.png)

<sub>Charts are drawn by `scripts/render_charts.py` from the marts and the dbt manifest, and refreshed by the [Chart images](.github/workflows/charts.yml) workflow.</sub>

| Plan paid | Generic dispensing rate | Plan paid PMPM | Members adherent (PDC ≥ 80%) |
|:---:|:---:|:---:|:---:|
| $9.41M | 79.0% | $261 | 76.4% of 4,198 member-therapies |

## What each layer does

| Layer | Models | Materialization | Key logic |
|---|---|---|---|
| Sources | `raw.fills`, `raw.members`, `raw.pharmacies` + seed `drug_reference` | tables / seed | Landed as text; `COPY INTO` in Snowflake |
| Staging | `stg_fills`, `stg_members`, `stg_pharmacies` | views | Trim and upper-case ids, cast types with a `to_money` macro, **de-duplicate** re-sent fills with `row_number()` |
| Intermediate | `int_fills_enriched` | ephemeral | Join drug attributes, gross cost, fill month |
| Core marts | `fct_pharmacy_fills` (**incremental**, `unique_key`), `dim_member`, `dim_drug` | tables | Star schema |
| Reporting marts | `mart_monthly_drug_spend`, `mart_member_adherence` | tables | Spend share (window function), generic rate, PMPM; PDC per member × class |
| Snapshot | `members_snapshot` | SCD Type 2 | `check` strategy on plan and state |

## Data tests (28)

- **Generic:** `unique`, `not_null`, `accepted_values`, `relationships` (fills → members, fills → drug reference).
- **Custom generic test** `not_negative` (`macros/test_not_negative.sql`) on costs, days supply and PDC.
- **Singular tests** (`tests/`): plan paid + copay reconciles to ingredient cost + fee; PDC between 0 and 1;
  no fill dated before the member's coverage started.

The raw feed deliberately contains lower-case member ids and re-sent duplicate fills; the tests prove staging
fixes both (the relationship and uniqueness tests would fail otherwise).

## How to run

```bash
git clone https://github.com/VarunNagalla/dbt-snowflake-pharmacy-elt.git
cd dbt-snowflake-pharmacy-elt
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python generate/generate_data.py                      # data/raw/*.csv
python scripts/load_raw.py                            # RAW schema in warehouse.duckdb
dbt build --profiles-dir .                            # seed, models, snapshot, 28 tests
python scripts/render_charts.py                       # assets/*.png
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .   # browse the docs site
```

### On Snowflake

1. Run [`snowflake/01_setup_and_load.sql`](snowflake/01_setup_and_load.sql) (warehouse, database, least-privilege
   `TRANSFORMER` role, file format, stage, `COPY INTO`).
2. `export SNOWFLAKE_ACCOUNT=... SNOWFLAKE_USER=...` (SSO via `externalbrowser`, no password in files).
3. `dbt build --profiles-dir . --target snowflake`

## Repository layout

```
generate/generate_data.py      synthetic members, pharmacies, fills (+ duplicates and dirty ids)
scripts/load_raw.py            CSV -> RAW schema (DuckDB)
seeds/drug_reference.csv       drug attributes (generic, maintenance, unit cost)
models/staging|intermediate|marts
snapshots/members_snapshot.yml SCD2
macros/                        to_money, not_negative test, schema naming
tests/                         singular data tests
snowflake/                     production setup and COPY INTO
scripts/render_charts.py       lineage + dashboard images
profiles.yml                   dev (DuckDB) and snowflake targets, secrets from env vars
```

## Skills demonstrated

**dbt** (sources, seeds, staging/intermediate/marts, ephemeral & incremental models, snapshots, macros, generic
and singular tests, docs) · **Snowflake** (RBAC, stages, file formats, `COPY INTO`) · **SQL** (window functions,
de-duplication, PDC) · **data quality testing** · **Python** · **GitHub Actions CI**

## Author

**Varun Nagalla** — Data Analyst | Data Engineer, Greater Chicago Area ·
[LinkedIn](https://www.linkedin.com/in/varunnagalla007) · [GitHub](https://github.com/VarunNagalla)

## License

[MIT](LICENSE)
