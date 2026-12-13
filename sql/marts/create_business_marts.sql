-- UrbanPulse Business Intelligence Layer
-- Monetary amounts are recorded USD amounts.
-- Trip counts represent accepted source records.

-- 1. Executive KPIs

CREATE OR REPLACE TABLE marts.executive_kpis AS
SELECT
    COUNT(*) AS total_trip_records,

    COUNT(DISTINCT source_month)
        AS months_analyzed,

    COUNT(DISTINCT pickup_location_id)
        AS active_pickup_locations,

    ROUND(SUM(positive_recorded_amount), 2)
        AS positive_amount,

    ROUND(SUM(negative_recorded_amount), 2)
        AS negative_amount,

    ROUND(SUM(net_recorded_amount), 2)
        AS net_amount,

    ROUND(AVG(net_recorded_amount), 2)
        AS avg_transaction_amount,

    ROUND(
        AVG(trip_distance) FILTER (
            WHERE has_positive_distance
        ), 2
    ) AS avg_distance_miles,

    ROUND(
        AVG(trip_duration_minutes) FILTER (
            WHERE has_positive_duration
        ), 2
    ) AS avg_duration_minutes,

    COUNT(*) FILTER (
        WHERE quality_status = 'VALID'
    ) AS valid_records,

    COUNT(*) FILTER (
        WHERE quality_status = 'WARNING'
    ) AS warning_records

FROM core.fact_trips;


-- 2. Monthly performance and growth

CREATE OR REPLACE TABLE marts.monthly_performance AS

WITH monthly AS (

    SELECT
        source_month,

        COUNT(*) AS trip_records,

        COUNT(DISTINCT date_key)
            AS active_days,

        ROUND(SUM(net_recorded_amount), 2)
            AS net_amount,

        ROUND(AVG(net_recorded_amount), 2)
            AS avg_transaction_amount,

        ROUND(
            AVG(trip_distance) FILTER (
                WHERE has_positive_distance
            ), 2
        ) AS avg_distance_miles,

        ROUND(
            AVG(trip_duration_minutes) FILTER (
                WHERE has_positive_duration
            ), 2
        ) AS avg_duration_minutes

    FROM core.fact_trips
    GROUP BY source_month

),

previous_period AS (

    SELECT
        *,

        LAG(trip_records) OVER (
            ORDER BY source_month
        ) AS previous_month_trips,

        LAG(net_amount) OVER (
            ORDER BY source_month
        ) AS previous_month_amount

    FROM monthly

)

SELECT
    *,

    ROUND(
        trip_records * 1.0 /
        NULLIF(active_days, 0), 2
    ) AS avg_daily_trips,

    ROUND(
        100.0 *
        (trip_records - previous_month_trips) /
        NULLIF(previous_month_trips, 0), 2
    ) AS trip_growth_pct,

    ROUND(
        100.0 *
        (net_amount - previous_month_amount) /
        NULLIF(previous_month_amount, 0), 2
    ) AS amount_growth_pct

FROM previous_period;


-- 3. Daily mobility trends

CREATE OR REPLACE TABLE marts.daily_trends AS
SELECT
    d.full_date,
    d.day_name,
    d.is_weekend,

    COUNT(*) AS trip_records,

    ROUND(SUM(f.net_recorded_amount), 2)
        AS net_amount,

    ROUND(AVG(f.net_recorded_amount), 2)
        AS avg_transaction_amount

FROM core.fact_trips AS f

JOIN core.dim_date AS d
    ON f.date_key = d.date_key

GROUP BY
    d.full_date,
    d.day_name,
    d.is_weekend;


-- 4. Hourly demand patterns

CREATE OR REPLACE TABLE marts.hourly_demand AS
SELECT
    f.source_month,
    t.hour_key,
    t.time_period,
    t.is_peak_hour,
    d.is_weekend,

    COUNT(*) AS trip_records,

    ROUND(SUM(f.net_recorded_amount), 2)
        AS net_amount,

    ROUND(
        AVG(f.trip_duration_minutes) FILTER (
            WHERE f.has_positive_duration
        ), 2
    ) AS avg_duration_minutes

FROM core.fact_trips AS f

JOIN core.dim_time AS t
    ON f.hour_key = t.hour_key

JOIN core.dim_date AS d
    ON f.date_key = d.date_key

GROUP BY
    f.source_month,
    t.hour_key,
    t.time_period,
    t.is_peak_hour,
    d.is_weekend;


-- 5. Geographical performance

CREATE OR REPLACE TABLE marts.zone_performance AS

WITH zones AS (

    SELECT
        f.source_month,
        l.location_id,
        l.borough,
        l.zone_name,
        l.location_category,

        COUNT(*) AS trip_records,

        ROUND(SUM(f.net_recorded_amount), 2)
            AS net_amount,

        ROUND(AVG(f.net_recorded_amount), 2)
            AS avg_transaction_amount,

        ROUND(
            AVG(f.trip_distance) FILTER (
                WHERE f.has_positive_distance
            ), 2
        ) AS avg_distance_miles,

        ROUND(
            AVG(f.trip_duration_minutes) FILTER (
                WHERE f.has_positive_duration
            ), 2
        ) AS avg_duration_minutes

    FROM core.fact_trips AS f

    JOIN core.dim_location AS l
        ON f.pickup_location_id = l.location_id

    GROUP BY
        f.source_month,
        l.location_id,
        l.borough,
        l.zone_name,
        l.location_category

)

SELECT
    *,

    DENSE_RANK() OVER (
        PARTITION BY source_month
        ORDER BY trip_records DESC
    ) AS monthly_demand_rank,

    ROUND(
        100.0 * trip_records /
        SUM(trip_records) OVER (
            PARTITION BY source_month
        ), 4
    ) AS monthly_trip_share_pct

FROM zones;


-- 6. Payment analysis

CREATE OR REPLACE TABLE marts.payment_analysis AS
SELECT
    f.source_month,
    p.payment_type,
    p.payment_description,
    p.payment_category,

    COUNT(*) AS trip_records,

    ROUND(SUM(f.net_recorded_amount), 2)
        AS net_amount,

    ROUND(AVG(f.net_recorded_amount), 2)
        AS avg_transaction_amount,

    ROUND(SUM(f.tip_amount), 2)
        AS recorded_tip_amount,

    ROUND(
        100.0 * COUNT(*) /
        SUM(COUNT(*)) OVER (
            PARTITION BY f.source_month
        ), 2
    ) AS payment_share_pct

FROM core.fact_trips AS f

JOIN core.dim_payment AS p
    ON f.payment_type = p.payment_type

GROUP BY
    f.source_month,
    p.payment_type,
    p.payment_description,
    p.payment_category;


-- 7. Airport route analytics
-- Location IDs: 1 EWR, 132 JFK, 138 LGA

CREATE OR REPLACE TABLE marts.airport_analytics AS
SELECT
    f.source_month,

    pu.zone_name AS pickup_zone,
    pu.borough AS pickup_borough,

    dr.zone_name AS dropoff_zone,
    dr.borough AS dropoff_borough,

    CASE
        WHEN f.pickup_location_id IN (1,132,138)
         AND f.dropoff_location_id IN (1,132,138)
            THEN 'Airport to Airport'

        WHEN f.pickup_location_id IN (1,132,138)
            THEN 'Airport Pickup'

        ELSE 'Airport Dropoff'

    END AS airport_trip_type,

    COUNT(*) AS trip_records,

    ROUND(SUM(f.net_recorded_amount), 2)
        AS net_amount,

    ROUND(AVG(f.net_recorded_amount), 2)
        AS avg_transaction_amount,

    ROUND(
        AVG(f.trip_distance) FILTER (
            WHERE f.has_positive_distance
        ), 2
    ) AS avg_distance_miles,

    ROUND(
        AVG(f.trip_duration_minutes) FILTER (
            WHERE f.has_positive_duration
        ), 2
    ) AS avg_duration_minutes

FROM core.fact_trips AS f

JOIN core.dim_location AS pu
    ON f.pickup_location_id = pu.location_id

JOIN core.dim_location AS dr
    ON f.dropoff_location_id = dr.location_id

WHERE
    f.pickup_location_id IN (1,132,138)
    OR f.dropoff_location_id IN (1,132,138)

GROUP BY
    f.source_month,
    pu.zone_name,
    pu.borough,
    dr.zone_name,
    dr.borough,
    airport_trip_type;


-- 8. Data quality monitoring

CREATE OR REPLACE TABLE marts.data_quality AS

WITH classified AS (

    SELECT
        source_month,
        quality_status
    FROM staging.stg_trips

    UNION ALL

    SELECT
        source_month,
        quality_status
    FROM staging.stg_quarantine

)

SELECT
    source_month,

    COUNT(*) AS total_records,

    COUNT(*) FILTER (
        WHERE quality_status = 'VALID'
    ) AS valid_records,

    COUNT(*) FILTER (
        WHERE quality_status = 'WARNING'
    ) AS warning_records,

    COUNT(*) FILTER (
        WHERE quality_status = 'REJECTED'
    ) AS rejected_records,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE quality_status IN (
                'VALID', 'WARNING'
            )
        ) / COUNT(*), 4
    ) AS acceptance_rate_pct,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE quality_status = 'REJECTED'
        ) / COUNT(*), 4
    ) AS rejection_rate_pct

FROM classified
GROUP BY source_month;
