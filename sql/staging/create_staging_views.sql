-- UrbanPulse: Staging layer
-- Source-aligned views over validated datasets.

CREATE OR REPLACE VIEW staging.stg_trips AS
SELECT *
FROM read_parquet(
    '__SILVER_PATH__',
    hive_partitioning = true
);


CREATE OR REPLACE VIEW staging.stg_quarantine AS
SELECT *
FROM read_parquet(
    '__QUARANTINE_PATH__',
    hive_partitioning = true
);


CREATE OR REPLACE VIEW staging.stg_taxi_zones AS
SELECT
    CAST(LocationID AS INTEGER) AS location_id,

    COALESCE(
        NULLIF(TRIM(Borough), ''),
        'Unknown'
    ) AS borough,

    COALESCE(
        NULLIF(TRIM(Zone), ''),
        'Unknown'
    ) AS zone_name,

    COALESCE(
        NULLIF(TRIM(service_zone), ''),
        'Unknown'
    ) AS service_zone,

    CASE
        WHEN LocationID = 264 THEN 'UNKNOWN'
        WHEN LocationID = 265 THEN 'OUTSIDE_NYC'
        ELSE 'STANDARD'
    END AS location_category

FROM read_csv(
    '__REFERENCE_PATH__',
    header = true,
    columns = {
        'LocationID': 'INTEGER',
        'Borough': 'VARCHAR',
        'Zone': 'VARCHAR',
        'service_zone': 'VARCHAR'
    }
);
