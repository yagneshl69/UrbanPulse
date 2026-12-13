SELECT *
FROM {{ source('core', 'dim_location') }}
