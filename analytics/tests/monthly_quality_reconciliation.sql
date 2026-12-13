SELECT *
FROM {{ ref('monthly_scorecard') }}
WHERE trip_records <> valid_records + warning_records
