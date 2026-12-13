-- UrbanPulse dimensional model

-- 1. Date dimension

CREATE OR REPLACE TABLE core.dim_date AS
SELECT
    CAST(strftime(d, '%Y%m%d') AS INTEGER)
        AS date_key,
    CAST(d AS DATE) AS full_date,
    year(d) AS year,
    quarter(d) AS quarter,
    month(d) AS month,
    monthname(d) AS month_name,
    day(d) AS day_of_month,
    dayname(d) AS day_name,
    isodow(d) AS day_of_week,
    isodow(d) IN (6, 7) AS is_weekend
FROM generate_series(
    (SELECT MIN(pickup_date)
     FROM staging.stg_trips),
    (SELECT MAX(pickup_date)
     FROM staging.stg_trips),
    INTERVAL '1 day'
) AS dates(d);


-- 2. Location dimension

CREATE OR REPLACE TABLE core.dim_location AS
SELECT
    location_id,

    CASE
        WHEN location_id = 264 THEN 'Unknown'
        WHEN location_id = 265 THEN 'Outside NYC'
        WHEN UPPER(TRIM(borough)) IN ('N/A', '')
            THEN 'Unknown'
        ELSE borough
    END AS borough,

    CASE
        WHEN UPPER(TRIM(zone_name)) IN ('N/A', '')
            THEN 'Unknown'
        ELSE zone_name
    END AS zone_name,

    CASE
        WHEN UPPER(TRIM(service_zone)) IN ('N/A', '')
            THEN 'Unknown'
        ELSE service_zone
    END AS service_zone,

    location_category

FROM staging.stg_taxi_zones;


-- 3. Payment dimension
-- Numeric source codes retained.
-- Descriptions are provisional pending
-- verification against the TLC data dictionary.

CREATE OR REPLACE TABLE core.dim_payment AS
SELECT *
FROM (
    VALUES
        (0, 'Flex Fare / Unconfirmed', 'Other'),
        (1, 'Credit Card', 'Electronic'),
        (2, 'Cash', 'Cash'),
        (3, 'No Charge', 'Adjustment'),
        (4, 'Dispute', 'Adjustment'),
        (5, 'Unknown', 'Other'),
        (6, 'Voided Trip', 'Adjustment'),
        (-1, 'Unrecognized or Missing', 'Other')
) AS payment(
    payment_type,
    payment_description,
    payment_category
);


-- 4. Time dimension
-- Peak periods are project-defined assumptions.

CREATE OR REPLACE TABLE core.dim_time AS
SELECT
    CAST(h AS INTEGER) AS hour_key,

    CASE
        WHEN h BETWEEN 0 AND 5 THEN 'Late Night'
        WHEN h BETWEEN 6 AND 11 THEN 'Morning'
        WHEN h BETWEEN 12 AND 16 THEN 'Afternoon'
        WHEN h BETWEEN 17 AND 20 THEN 'Evening'
        ELSE 'Night'
    END AS time_period,

    h BETWEEN 7 AND 9
        OR h BETWEEN 16 AND 19
        AS is_peak_hour

FROM range(24) AS hours(h);


-- 5. Central fact view

CREATE OR REPLACE VIEW core.fact_trips AS
SELECT
    source_month,
    vendor_id,

    CAST(
        strftime(pickup_date, '%Y%m%d')
        AS INTEGER
    ) AS date_key,

    pickup_hour AS hour_key,

    pickup_datetime,
    dropoff_datetime,

    pickup_location_id,
    dropoff_location_id,

    CASE
        WHEN payment_type IN (0,1,2,3,4,5,6)
            THEN payment_type
        ELSE -1
    END AS payment_type,

    passenger_count,
    rate_code_id,

    trip_distance,
    trip_duration_minutes,
    average_speed_mph,
    fare_per_mile,
    tip_percentage,

    fare_amount,
    extra,
    mta_tax,
    tip_amount,
    tolls_amount,
    improvement_surcharge,
    congestion_surcharge,
    airport_fee,
    total_amount,

    CASE
        WHEN total_amount > 0
            THEN total_amount
        ELSE 0
    END AS positive_recorded_amount,

    CASE
        WHEN total_amount < 0
            THEN total_amount
        ELSE 0
    END AS negative_recorded_amount,

    total_amount AS net_recorded_amount,

    trip_distance > 0
        AS has_positive_distance,

    trip_duration_minutes > 0
        AS has_positive_duration,

    quality_status,
    quality_flags,
    quality_flag_count

FROM staging.stg_trips;
