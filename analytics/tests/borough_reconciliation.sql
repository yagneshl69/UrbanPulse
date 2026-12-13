WITH actual AS (
    SELECT SUM(trip_records) AS records
    FROM {{ ref('borough_performance') }}
),

expected AS (
    SELECT COUNT(*) AS records
    FROM {{ ref('stg_fact_trips') }}
)

SELECT
    actual.records AS actual_records,
    expected.records AS expected_records
FROM actual
CROSS JOIN expected
WHERE actual.records <> expected.records
