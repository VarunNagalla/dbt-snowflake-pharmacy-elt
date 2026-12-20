-- Production setup on Snowflake (reference). Locally the same models run on DuckDB.
-- Run as an admin role once; credentials are never stored in the repo.

-- Warehouse, database and schemas
CREATE WAREHOUSE IF NOT EXISTS TRANSFORM_WH WAREHOUSE_SIZE = XSMALL AUTO_SUSPEND = 60 AUTO_RESUME = TRUE;
CREATE DATABASE IF NOT EXISTS PHARMACY;
CREATE SCHEMA IF NOT EXISTS PHARMACY.RAW;
CREATE SCHEMA IF NOT EXISTS PHARMACY.ANALYTICS;

-- Least-privilege role for dbt
CREATE ROLE IF NOT EXISTS TRANSFORMER;
GRANT USAGE ON WAREHOUSE TRANSFORM_WH TO ROLE TRANSFORMER;
GRANT USAGE ON DATABASE PHARMACY TO ROLE TRANSFORMER;
GRANT USAGE ON SCHEMA PHARMACY.RAW TO ROLE TRANSFORMER;
GRANT SELECT ON ALL TABLES IN SCHEMA PHARMACY.RAW TO ROLE TRANSFORMER;
GRANT SELECT ON FUTURE TABLES IN SCHEMA PHARMACY.RAW TO ROLE TRANSFORMER;
GRANT ALL ON SCHEMA PHARMACY.ANALYTICS TO ROLE TRANSFORMER;

-- Landing: files arrive in cloud storage; a storage integration avoids keys in SQL
CREATE FILE FORMAT IF NOT EXISTS PHARMACY.RAW.CSV_FMT
    TYPE = CSV SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"' NULL_IF = ('', 'NULL');

CREATE STAGE IF NOT EXISTS PHARMACY.RAW.LANDING
    URL = 's3://example-bucket/pharmacy/'          -- or azure://<account>.blob.core.windows.net/<container>/pharmacy/
    STORAGE_INTEGRATION = PHARMACY_LANDING_INT
    FILE_FORMAT = PHARMACY.RAW.CSV_FMT;

-- Raw tables are all VARCHAR on purpose: typing and cleaning happen in dbt staging models
CREATE TABLE IF NOT EXISTS PHARMACY.RAW.FILLS (
    fill_id VARCHAR, member_id VARCHAR, ndc_code VARCHAR, pharmacy_id VARCHAR, fill_date VARCHAR,
    days_supply VARCHAR, quantity VARCHAR, ingredient_cost VARCHAR, dispensing_fee VARCHAR,
    member_copay VARCHAR, plan_paid VARCHAR,
    _loaded_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(), _source_file VARCHAR
);

COPY INTO PHARMACY.RAW.FILLS (fill_id, member_id, ndc_code, pharmacy_id, fill_date, days_supply, quantity,
                              ingredient_cost, dispensing_fee, member_copay, plan_paid, _source_file)
FROM (SELECT $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, METADATA$FILENAME FROM @PHARMACY.RAW.LANDING/fills/)
ON_ERROR = 'ABORT_STATEMENT';

-- Then, from the repo:  dbt build --profiles-dir . --target snowflake
