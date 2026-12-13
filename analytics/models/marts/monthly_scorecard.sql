SELECT
    m.source_month,
    m.trip_records,
    m.active_days,
    m.avg_daily_trips,
    m.net_amount,
    m.avg_transaction_amount,
    m.trip_growth_pct,
    m.amount_growth_pct,

    q.valid_records,
    q.warning_records,
    q.rejected_records,
    q.acceptance_rate_pct,

    ROUND(
        100.0 * q.warning_records /
        NULLIF(q.total_records, 0), 4
    ) AS warning_rate_pct

FROM {{ source('business', 'monthly_performance') }} AS m

JOIN {{ source('business', 'data_quality') }} AS q
    ON m.source_month = q.source_month
