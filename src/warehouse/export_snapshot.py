"""Export a portable, aggregated UrbanPulse dashboard database."""

from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]

SOURCE = ROOT / "data/warehouse/urbanpulse.duckdb"
TARGET = ROOT / "public_demo/data/urbanpulse_snapshot.duckdb"
TEMP = TARGET.with_suffix(".tmp.duckdb")


def export_snapshot():
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)

    TARGET.parent.mkdir(parents=True, exist_ok=True)

    if TEMP.exists():
        TEMP.unlink()

    con = duckdb.connect(str(TEMP))

    try:
        con.execute("SET threads = 2")
        con.execute("SET memory_limit = '2GB'")

        source_path = str(SOURCE).replace("'", "''")

        con.execute(
            f"ATTACH '{source_path}' AS source_db (READ_ONLY)"
        )

        for schema in ("marts", "analytics", "audit", "demo"):
            con.execute(
                f"CREATE SCHEMA IF NOT EXISTS {schema}"
            )

        tables = [
            ("marts", "monthly_performance"),
            ("marts", "daily_trends"),
            ("marts", "hourly_demand"),
            ("marts", "zone_performance"),
            ("marts", "payment_analysis"),
            ("marts", "airport_analytics"),
            ("marts", "data_quality"),
            ("marts", "executive_kpis"),
            ("analytics", "monthly_scorecard"),
            ("analytics", "borough_performance"),
            ("analytics", "demand_trends"),
        ]

        print("=" * 65)
        print("URBANPULSE PUBLIC SNAPSHOT EXPORT")
        print("=" * 65)

        for schema, table in tables:
            name = f"{schema}.{table}"

            con.execute(f"""
                CREATE TABLE {name} AS
                SELECT *
                FROM source_db.{name}
            """)

            count = con.execute(
                f"SELECT COUNT(*) FROM {name}"
            ).fetchone()[0]

            print(f"{name:45s} {count:>10,}")

        # Monthly additive executive metrics.
        con.execute("""
            CREATE TABLE demo.monthly_kpis AS
            SELECT
                source_month,
                COUNT(*) AS trips,
                SUM(net_recorded_amount) AS net_amount,
                COUNT(net_recorded_amount) AS amount_count,
                SUM(positive_recorded_amount) AS positive_amount,
                SUM(negative_recorded_amount) AS negative_amount,
                SUM(trip_distance) FILTER (
                    WHERE has_positive_distance
                ) AS positive_distance_sum,
                COUNT(trip_distance) FILTER (
                    WHERE has_positive_distance
                ) AS positive_distance_count
            FROM source_db.core.fact_trips
            GROUP BY source_month
        """)

        # Exact distinct pickup locations for any month selection.
        con.execute("""
            CREATE TABLE demo.monthly_locations AS
            SELECT DISTINCT
                source_month,
                pickup_location_id
            FROM source_db.core.fact_trips
        """)

        # Preserve weekday/hour combinations.
        con.execute("""
            CREATE TABLE demo.weekday_hourly AS
            SELECT
                source_month,
                dayname(pickup_datetime) AS weekday,
                hour_key AS hour,
                COUNT(*) AS trips
            FROM source_db.core.fact_trips
            GROUP BY source_month, weekday, hour
        """)

        # Aggregate quarantine reasons without raw records.
        con.execute("""
            CREATE TABLE demo.quarantine_reasons AS
            SELECT
                source_month,
                rule_id,
                COUNT(*) AS violations
            FROM source_db.staging.stg_quarantine,
            UNNEST(rejection_reasons) AS r(rule_id)
            GROUP BY source_month, rule_id
        """)

        # Exclude error messages that may contain private paths.
        con.execute("""
            CREATE TABLE audit.pipeline_runs AS
            SELECT
                source_month,
                started_at,
                status,
                input_records,
                output_records,
                rejected_records,
                execution_seconds
            FROM source_db.audit.pipeline_runs
        """)

        # Use a neutral label until code 0 is verified
        # against the applicable source data dictionary.
        con.execute("""
            UPDATE marts.payment_analysis
            SET payment_description = 'Payment code 0 (unverified)'
            WHERE payment_type = 0
        """)

        print("\nAdditional analytical tables:")

        for name in (
            "demo.monthly_kpis",
            "demo.monthly_locations",
            "demo.weekday_hourly",
            "demo.quarantine_reasons",
            "audit.pipeline_runs",
        ):
            count = con.execute(
                f"SELECT COUNT(*) FROM {name}"
            ).fetchone()[0]

            print(f"{name:45s} {count:>10,}")

        print("\nValidating snapshot reconciliation...")

        raw, valid, warning, rejected = con.execute("""
            SELECT
                SUM(total_records),
                SUM(valid_records),
                SUM(warning_records),
                SUM(rejected_records)
            FROM marts.data_quality
        """).fetchone()

        trips, amount = con.execute("""
            SELECT SUM(trips), SUM(net_amount)
            FROM demo.monthly_kpis
        """).fetchone()

        source_trips, source_amount = con.execute("""
            SELECT
                COUNT(*),
                SUM(net_recorded_amount)
            FROM source_db.core.fact_trips
        """).fetchone()

        assert raw == valid + warning + rejected
        assert trips == valid + warning
        assert trips == source_trips
        assert abs(float(amount) - float(source_amount)) < 0.01

        print(f"Raw records:          {raw:,}")
        print(f"Accepted records:     {trips:,}")
        print(f"Valid records:        {valid:,}")
        print(f"Warning records:      {warning:,}")
        print(f"Quarantined records:  {rejected:,}")
        print(f"Net recorded amount:  ${amount:,.2f}")
        print(f"Unaccounted records:  {raw - trips - rejected:,}")

        # Validate each month's counts independently.
        mismatches = con.execute("""
            SELECT COUNT(*)
            FROM demo.monthly_kpis k
            FULL OUTER JOIN marts.data_quality q
                USING (source_month)
            WHERE k.trips IS NULL
               OR q.total_records IS NULL
               OR k.trips <>
                   q.valid_records + q.warning_records
               OR q.total_records <>
                   k.trips + q.rejected_records
        """).fetchone()[0]

        assert mismatches == 0

        print("Monthly reconciliation: PASSED")

        con.execute("DETACH source_db")
        con.execute("CHECKPOINT")

    except Exception:
        con.close()
        TEMP.unlink(missing_ok=True)
        raise

    else:
        con.close()

    TEMP.replace(TARGET)

    print("\nSnapshot export: SUCCESS")
    print(f"File: {TARGET}")
    print(f"Size: {TARGET.stat().st_size / 1024**2:.2f} MB")


if __name__ == "__main__":
    export_snapshot()
