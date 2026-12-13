SELECT *
FROM {{ source('core', 'fact_trips') }}
