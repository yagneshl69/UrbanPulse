"""
UrbanPulse - Urban Mobility Intelligence Dashboard.

Interactive business analytics powered by
Streamlit, Plotly, DuckDB and dbt.
"""

import os
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

DB_PATH = Path(
    os.getenv(
        "URBANPULSE_DB_PATH",
        str(ROOT / "data/warehouse/urbanpulse.duckdb")
    )
)

st.set_page_config(
    page_title="UrbanPulse | Mobility Intelligence",
    page_icon="🚕",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}
[data-testid="stMetric"] {
    border: 1px solid rgba(128,128,128,0.25);
    padding: 18px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=60, show_spinner=False)
def query(sql, params=()):
    with duckdb.connect(
        str(DB_PATH), read_only=True
    ) as con:
        con.execute("SET threads = 2")
        con.execute("SET memory_limit = '2GB'")
        return con.execute(
            sql, list(params)
        ).fetchdf()


def show_chart(fig):
    if any(
        getattr(trace, "x", None) is not None
        and getattr(trace, "type", "") == "bar"
        and getattr(trace, "orientation", None) != "h"
        for trace in fig.data
    ):
        fig.update_xaxes(type="category")

    fig.update_layout(
        margin=dict(l=20, r=20, t=50, b=20),
        height=420,
        legend_title_text=""
    )
    st.plotly_chart(
        fig, use_container_width=True
    )


def download_csv(df, filename, key):
    st.download_button(
        "Download CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
        key=key
    )


if not DB_PATH.exists():
    st.error(
        "Warehouse not found. Run the UrbanPulse "
        "pipeline before launching the dashboard."
    )
    st.stop()


st.title("🚕 UrbanPulse")
st.subheader("Urban Mobility Intelligence Platform")

st.markdown("""
UrbanPulse is an end-to-end data engineering and business
intelligence platform that transforms millions of real-world
urban mobility records into actionable insights through
automated PySpark pipelines and robust data quality validation.

It integrates a dimensional DuckDB warehouse, advanced SQL
analytics and dbt models to uncover mobility demand patterns,
geographic trends and financial performance.

An interactive Streamlit dashboard delivers dynamic reporting,
business intelligence and pipeline monitoring, supported by
automated testing and execution auditing.
""")


st.caption(
    "NYC Yellow Taxi | Data Engineering "
    "• Business Intelligence • Data Quality"
)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("UrbanPulse")

st.sidebar.markdown("### Reporting filters")

available_months = query("""
    SELECT DISTINCT source_month
    FROM marts.monthly_performance
    ORDER BY source_month
""")["source_month"].tolist()

selected_months = st.sidebar.multiselect(
    "Reporting months",
    options=available_months,
    default=available_months
)

if not selected_months:
    st.warning("Select at least one reporting month.")
    st.stop()

placeholders = ",".join(
    "?" for _ in selected_months
)

params = tuple(selected_months)

if st.sidebar.button("Refresh warehouse data"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.divider()

st.sidebar.markdown("""
**Technology Stack**

- Python
- PySpark
- DuckDB
- SQL
- dbt Core
- Streamlit
- Plotly

**Data Source**

[NYC Taxi & Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
""")

st.sidebar.caption(
    "Historical data — not a live taxi tracking system."
)


# --------------------------------------------------
# EXECUTIVE METRICS
# --------------------------------------------------

kpi = query(f"""
    SELECT
        COUNT(*) AS trips,
        SUM(net_recorded_amount) AS net_amount,
        AVG(net_recorded_amount) AS avg_amount,
        AVG(trip_distance) FILTER (
            WHERE has_positive_distance
        ) AS avg_distance,
        COUNT(DISTINCT pickup_location_id)
            AS locations
    FROM core.fact_trips
    WHERE source_month IN ({placeholders})
""", params).iloc[0]

quality = query(f"""
    SELECT *
    FROM marts.data_quality
    WHERE source_month IN ({placeholders})
    ORDER BY source_month
""", params)

raw_records = int(quality["total_records"].sum())
valid_records = int(quality["valid_records"].sum())
warning_records = int(quality["warning_records"].sum())
rejected_records = int(quality["rejected_records"].sum())

accepted = valid_records + warning_records

acceptance_rate = (
    100 * accepted / raw_records
    if raw_records else 0
)

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Accepted trip records",
    f"{int(kpi['trips']):,}"
)

c2.metric(
    "Net recorded amount",
    f"${kpi['net_amount']/1e6:,.2f}M"
)

c3.metric(
    "Average transaction",
    f"${kpi['avg_amount']:,.2f}"
)

c4.metric(
    "Data acceptance rate",
    f"{acceptance_rate:.4f}%"
)

st.caption(
    "Amounts are recorded USD transactions, "
    "not verified taxi operator revenue. "
    "Accepted records include quality warnings."
)

overview, demand, geography, financial, dq = st.tabs([
    "Executive Overview",
    "Demand Intelligence",
    "Geographic Analytics",
    "Financial Analytics",
    "Data Quality & Operations"
])


# --------------------------------------------------
# TAB 1: EXECUTIVE OVERVIEW
# --------------------------------------------------

with overview:

    st.header("Executive performance")

    monthly = query(f"""
        SELECT *
        FROM analytics.monthly_scorecard
        WHERE source_month IN ({placeholders})
        ORDER BY source_month
    """, params)

    a, b = st.columns(2)

    with a:
        show_chart(px.bar(
            monthly,
            x="source_month",
            y="trip_records",
            color="source_month",
            title="Monthly trip volume",
            labels={
                "source_month": "Month",
                "trip_records": "Trip records"
            }
        ))

    with b:
        show_chart(px.bar(
            monthly,
            x="source_month",
            y="net_amount",
            color="source_month",
            title="Monthly net recorded amount",
            labels={
                "source_month": "Month",
                "net_amount": "Amount (USD)"
            }
        ))

    st.subheader("Monthly business scorecard")

    st.dataframe(
        monthly,
        use_container_width=True,
        hide_index=True
    )

    download_csv(
        monthly, "monthly_scorecard.csv", "monthly"
    )

    if len(monthly) == 2:
        first = monthly.iloc[0]
        last = monthly.iloc[-1]

        growth = (
            last["avg_daily_trips"]
            / first["avg_daily_trips"] - 1
        ) * 100

        st.info(
            f"Average daily recorded trip volume "
            f"changed by {growth:+.2f}% between "
            f"the two selected months. Daily averages "
            f"account for different month lengths."
        )


# --------------------------------------------------
# TAB 2: DEMAND INTELLIGENCE
# --------------------------------------------------

with demand:

    st.header("Demand and temporal patterns")

    daily = query(f"""
        SELECT *
        FROM analytics.demand_trends
        WHERE strftime(full_date, '%Y-%m')
            IN ({placeholders})
        ORDER BY full_date
    """, params)

    show_chart(px.line(
        daily,
        x="full_date",
        y=[
            "trip_records",
            "rolling_7day_avg_trips"
        ],
        title="Daily trips and 7-day rolling average",
        labels={
            "full_date": "Date",
            "value": "Trip records",
            "variable": "Metric"
        }
    ))

    hourly = query(f"""
        SELECT
            hour_key AS hour,
            COUNT(*) AS trips
        FROM core.fact_trips
        WHERE source_month IN ({placeholders})
        GROUP BY hour_key
        ORDER BY hour_key
    """, params)

    peak = hourly.loc[hourly["trips"].idxmax()]

    st.metric(
        "Peak recorded pickup hour",
        f"{int(peak['hour']):02d}:00",
        f"{int(peak['trips']):,} records",
        delta_color="off"
    )

    show_chart(px.bar(
        hourly,
        x="hour",
        y="trips",
        title="Pickup volume by hour",
        labels={
            "hour": "Hour — NYC local time",
            "trips": "Trip records"
        }
    ))

    heatmap = query(f"""
        SELECT
            dayname(pickup_datetime) AS weekday,
            hour_key AS hour,
            COUNT(*) AS trips
        FROM core.fact_trips
        WHERE source_month IN ({placeholders})
        GROUP BY dayname(pickup_datetime), hour_key
    """, params)

    days = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]

    matrix = heatmap.pivot(
        index="weekday",
        columns="hour",
        values="trips"
    ).reindex(
        index=days,
        columns=range(24)
    ).fillna(0)

    show_chart(px.imshow(
        matrix,
        aspect="auto",
        color_continuous_scale="Blues",
        title="Pickup demand heatmap",
        labels={
            "x": "Hour",
            "y": "Weekday",
            "color": "Trips"
        }
    ))

    download_csv(daily, "daily_trends.csv", "daily")


# --------------------------------------------------
# TAB 3: GEOGRAPHIC ANALYTICS
# --------------------------------------------------

with geography:

    st.header("Geographic mobility intelligence")

    borough = query(f"""
        SELECT
            borough,
            location_category,
            SUM(trip_records) AS trips,
            ROUND(SUM(net_amount), 2) AS net_amount
        FROM analytics.borough_performance
        WHERE source_month IN ({placeholders})
        GROUP BY borough, location_category
        ORDER BY trips DESC
    """, params)

    show_chart(px.bar(
        borough.sort_values("trips"),
        x="trips",
        y="borough",
        orientation="h",
        color="location_category",
        title="Pickup records by borough"
    ))

    top_n = st.slider(
        "Number of pickup zones",
        min_value=5,
        max_value=25,
        value=10
    )

    zones = query(f"""
        SELECT
            l.borough,
            l.zone_name,
            COUNT(*) AS trips,
            ROUND(
                SUM(f.net_recorded_amount), 2
            ) AS net_amount
        FROM core.fact_trips f
        JOIN core.dim_location l
            ON f.pickup_location_id = l.location_id
        WHERE f.source_month IN ({placeholders})
          AND l.location_category = 'STANDARD'
        GROUP BY l.borough, l.zone_name
        ORDER BY trips DESC
        LIMIT ?
    """, params + (top_n,))

    show_chart(px.bar(
        zones.sort_values("trips"),
        x="trips",
        y="zone_name",
        color="borough",
        orientation="h",
        title="Top pickup zones"
    ))

    st.dataframe(
        zones,
        use_container_width=True,
        hide_index=True
    )

    download_csv(zones, "pickup_zones.csv", "zones")

    st.caption(
        "Unknown and outside-NYC locations are "
        "retained separately in borough totals."
    )


# --------------------------------------------------
# TAB 4: FINANCIAL ANALYTICS
# --------------------------------------------------

with financial:

    st.header("Transaction and payment intelligence")

    amounts = query(f"""
        SELECT
            SUM(positive_recorded_amount)
                AS positive_amount,
            SUM(negative_recorded_amount)
                AS negative_amount,
            SUM(net_recorded_amount)
                AS net_amount
        FROM core.fact_trips
        WHERE source_month IN ({placeholders})
    """, params).iloc[0]

    a, b, c = st.columns(3)

    a.metric(
        "Positive recorded amounts",
        f"${amounts['positive_amount']:,.2f}"
    )

    b.metric(
        "Negative recorded amounts",
        f"${amounts['negative_amount']:,.2f}"
    )

    c.metric(
        "Net recorded amounts",
        f"${amounts['net_amount']:,.2f}"
    )

    payments = query(f"""
        SELECT
            p.payment_description,
            COUNT(*) AS trips,
            ROUND(
                SUM(f.net_recorded_amount), 2
            ) AS net_amount
        FROM core.fact_trips f
        JOIN core.dim_payment p
            ON f.payment_type = p.payment_type
        WHERE f.source_month IN ({placeholders})
        GROUP BY p.payment_description
        ORDER BY trips DESC
    """, params)

    a, b = st.columns(2)

    with a:
        show_chart(px.pie(
            payments,
            names="payment_description",
            values="trips",
            hole=0.5,
            title="Payment method distribution"
        ))

    with b:
        show_chart(px.bar(
            payments,
            x="payment_description",
            y="net_amount",
            title="Net amounts by payment method"
        ))

    st.dataframe(
        payments,
        use_container_width=True,
        hide_index=True
    )

    download_csv(
        payments, "payment_analysis.csv", "payments"
    )

    st.subheader("Airport trip segments")

    airports = query(f"""
        WITH segments AS (
            SELECT
                CASE
                    WHEN pickup_location_id IN (1,132,138)
                     AND dropoff_location_id IN (1,132,138)
                        THEN 'Airport to Airport'
                    WHEN pickup_location_id IN (1,132,138)
                        THEN 'Airport Pickup'
                    WHEN dropoff_location_id IN (1,132,138)
                        THEN 'Airport Dropoff'
                    ELSE 'Non-airport'
                END AS segment,
                net_recorded_amount
            FROM core.fact_trips
            WHERE source_month IN ({placeholders})
        )
        SELECT
            segment,
            COUNT(*) AS trips,
            ROUND(
                SUM(net_recorded_amount), 2
            ) AS net_amount
        FROM segments
        WHERE segment <> 'Non-airport'
        GROUP BY segment
        ORDER BY trips DESC
    """, params)

    show_chart(px.bar(
        airports,
        x="segment",
        y="trips",
        color="segment",
        title="Airport-related trip records"
    ))

    st.caption(
        "Airport segments use TLC zone IDs "
        "1, 132 and 138. Negative amounts are "
        "preserved rather than assumed to be errors."
    )


# --------------------------------------------------
# TAB 5: DATA QUALITY AND OPERATIONS
# --------------------------------------------------

with dq:

    st.header("Data quality and pipeline monitoring")

    a, b, c, d = st.columns(4)

    a.metric("Raw records", f"{raw_records:,}")
    b.metric("Valid records", f"{valid_records:,}")
    c.metric("Warning records", f"{warning_records:,}")
    d.metric("Quarantined records", f"{rejected_records:,}")

    unaccounted = (
        raw_records
        - valid_records
        - warning_records
        - rejected_records
    )

    if unaccounted == 0:
        st.success(
            "Record reconciliation passed: "
            "zero unaccounted records."
        )
    else:
        st.error(
            f"Reconciliation failed: "
            f"{unaccounted:,} unaccounted records."
        )

    quality_long = quality.melt(
        id_vars="source_month",
        value_vars=[
            "valid_records",
            "warning_records",
            "rejected_records"
        ],
        var_name="classification",
        value_name="records"
    )

    show_chart(px.bar(
        quality_long,
        x="source_month",
        y="records",
        color="classification",
        title="Monthly data quality distribution",
        color_discrete_map={
            "valid_records": "#16a34a",
            "warning_records": "#f59e0b",
            "rejected_records": "#dc2626"
        }
    ))

    reasons = query(f"""
        SELECT
            rule_id,
            COUNT(*) AS violations
        FROM staging.stg_quarantine,
        UNNEST(rejection_reasons) AS r(rule_id)
        WHERE source_month IN ({placeholders})
        GROUP BY rule_id
        ORDER BY violations DESC
    """, params)

    show_chart(px.bar(
        reasons,
        x="rule_id",
        y="violations",
        title="Quarantine rule violations"
    ))

    st.subheader("Monthly quality scorecard")

    st.dataframe(
        quality,
        use_container_width=True,
        hide_index=True
    )

    download_csv(
        quality, "data_quality.csv", "quality"
    )

    st.subheader("Pipeline execution history")

    runs = query("""
        SELECT
            source_month,
            started_at,
            status,
            input_records,
            output_records,
            rejected_records,
            ROUND(execution_seconds, 2)
                AS execution_seconds,
            error_message
        FROM audit.pipeline_runs
        ORDER BY started_at DESC
    """)

    st.dataframe(
        runs,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Execution history covers complete pipeline "
        "runs and is not restricted by the month filter."
    )

    download_csv(
        runs, "pipeline_history.csv", "runs"
    )


st.divider()

st.caption(
    "UrbanPulse | Independent portfolio project "
    "by Yagnesh L | NYC TLC public data"
)
