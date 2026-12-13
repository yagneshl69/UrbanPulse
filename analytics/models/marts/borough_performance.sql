WITH borough_metrics AS (

    SELECT
        f.source_month,
        l.borough,
        l.location_category,

        COUNT(*) AS trip_records,

        ROUND(
            SUM(f.net_recorded_amount), 2
        ) AS net_amount,

        ROUND(
            AVG(f.net_recorded_amount), 2
        ) AS avg_transaction_amount,

        ROUND(
            AVG(f.trip_distance) FILTER (
                WHERE f.has_positive_distance
            ), 2
        ) AS avg_distance_miles

    FROM {{ ref('stg_fact_trips') }} AS f

    JOIN {{ ref('stg_locations') }} AS l
        ON f.pickup_location_id = l.location_id

    GROUP BY
        f.source_month,
        l.borough,
        l.location_category

)

SELECT
    *,

    DENSE_RANK() OVER (
        PARTITION BY source_month
        ORDER BY trip_records DESC
    ) AS borough_rank,

    ROUND(
        100.0 * trip_records /
        SUM(trip_records) OVER (
            PARTITION BY source_month
        ), 4
    ) AS trip_share_pct

FROM borough_metrics
