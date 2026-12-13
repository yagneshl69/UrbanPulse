WITH daily AS (

    SELECT
        full_date,
        day_name,
        is_weekend,
        trip_records,
        net_amount

    FROM {{ source('business', 'daily_trends') }}

)

SELECT
    *,

    ROUND(
        AVG(trip_records) OVER (
            ORDER BY full_date
            ROWS BETWEEN 6 PRECEDING
            AND CURRENT ROW
        ), 2
    ) AS rolling_7day_avg_trips,

    LAG(trip_records, 7) OVER (
        ORDER BY full_date
    ) AS previous_week_trips,

    ROUND(
        100.0 * (
            trip_records -
            LAG(trip_records, 7) OVER (
                ORDER BY full_date
            )
        ) /
        NULLIF(
            LAG(trip_records, 7) OVER (
                ORDER BY full_date
            ), 0
        ), 2
    ) AS weekly_growth_pct

FROM daily
