"""
UrbanPulse - Business Analytics Builder.

Creates analytical marts and validates
business metrics against the fact model.
"""

from pathlib import Path
from time import perf_counter

from src.warehouse.connection import get_connection


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SQL_PATH = (
    PROJECT_ROOT
    / "sql"
    / "marts"
    / "create_business_marts.sql"
)


def build_marts():

    start = perf_counter()
    con = get_connection()

    try:

        print("=" * 70)
        print("URBANPULSE - BUSINESS ANALYTICS MARTS")
        print("=" * 70)

        con.execute("BEGIN TRANSACTION")

        try:

            con.execute(
                SQL_PATH.read_text(encoding="utf-8")
            )

            print("\n1. ANALYTICAL MARTS")

            marts = [
                "executive_kpis",
                "monthly_performance",
                "daily_trends",
                "hourly_demand",
                "zone_performance",
                "payment_analysis",
                "airport_analytics",
                "data_quality"
            ]

            for table in marts:

                count = con.execute(
                    f"SELECT COUNT(*) FROM marts.{table}"
                ).fetchone()[0]

                print(f"{table:<25}: {count:,}")

                if count == 0:
                    raise RuntimeError(
                        f"Empty analytical mart: {table}"
                    )

            print("\n2. EXECUTIVE KPIs")

            result = con.execute("""
                SELECT *
                FROM marts.executive_kpis
            """).fetchdf()

            print(result.T.to_string(header=False))

            print("\n3. MONTHLY PERFORMANCE")

            print(
                con.execute("""
                    SELECT
                        source_month,
                        trip_records,
                        active_days,
                        avg_daily_trips,
                        net_amount,
                        avg_transaction_amount,
                        trip_growth_pct,
                        amount_growth_pct
                    FROM marts.monthly_performance
                    ORDER BY source_month
                """).fetchdf().to_string(index=False)
            )

            print("\n4. TOP 10 PICKUP ZONES")

            print(
                con.execute("""
                    SELECT
                        borough,
                        zone_name,
                        SUM(trip_records) AS trips,
                        ROUND(SUM(net_amount), 2)
                            AS net_amount
                    FROM marts.zone_performance
                    WHERE location_category = 'STANDARD'
                    GROUP BY borough, zone_name
                    ORDER BY trips DESC
                    LIMIT 10
                """).fetchdf().to_string(index=False)
            )

            print("\n5. TOP 10 DEMAND HOURS")

            print(
                con.execute("""
                    SELECT
                        hour_key,
                        SUM(trip_records) AS trips,
                        ROUND(SUM(net_amount), 2)
                            AS net_amount
                    FROM marts.hourly_demand
                    GROUP BY hour_key
                    ORDER BY trips DESC
                    LIMIT 10
                """).fetchdf().to_string(index=False)
            )

            print("\n6. PAYMENT DISTRIBUTION")

            print(
                con.execute("""
                    SELECT
                        payment_type,
                        payment_description,
                        SUM(trip_records) AS trips,
                        ROUND(SUM(net_amount), 2)
                            AS net_amount
                    FROM marts.payment_analysis
                    GROUP BY
                        payment_type,
                        payment_description
                    ORDER BY trips DESC
                """).fetchdf().to_string(index=False)
            )

            print("\n7. AIRPORT TRIP SEGMENTS")

            print(
                con.execute("""
                    SELECT
                        airport_trip_type,
                        SUM(trip_records) AS trips,
                        ROUND(SUM(net_amount), 2)
                            AS net_amount
                    FROM marts.airport_analytics
                    GROUP BY airport_trip_type
                    ORDER BY trips DESC
                """).fetchdf().to_string(index=False)
            )

            print("\n8. DATA QUALITY")

            print(
                con.execute("""
                    SELECT *
                    FROM marts.data_quality
                    ORDER BY source_month
                """).fetchdf().to_string(index=False)
            )

            print("\n9. BUSINESS METRIC RECONCILIATION")

            fact_count = con.execute("""
                SELECT COUNT(*)
                FROM core.fact_trips
            """).fetchone()[0]

            reconciliation_tables = [
                "monthly_performance",
                "daily_trends",
                "hourly_demand",
                "zone_performance",
                "payment_analysis"
            ]

            executive_count = con.execute("""
                SELECT total_trip_records
                FROM marts.executive_kpis
            """).fetchone()[0]

            if executive_count != fact_count:
                raise RuntimeError(
                    "Executive KPI reconciliation failed."
                )

            for table in reconciliation_tables:

                count = con.execute(f"""
                    SELECT SUM(trip_records)
                    FROM marts.{table}
                """).fetchone()[0]

                print(
                    f"{table:<25}: {count:,}"
                )

                if count != fact_count:
                    raise RuntimeError(
                        f"Reconciliation failed: {table}"
                    )

            fact_amount = con.execute("""
                SELECT SUM(net_recorded_amount)
                FROM core.fact_trips
            """).fetchone()[0]

            for table in reconciliation_tables:

                amount = con.execute(f"""
                    SELECT SUM(net_amount)
                    FROM marts.{table}
                """).fetchone()[0]

                if abs(amount - fact_amount) > 0.10:
                    raise RuntimeError(
                        f"Financial mismatch: {table}"
                    )

            print("Financial reconciliation: PASSED")

            airport_fact_count = con.execute("""
                SELECT COUNT(*)
                FROM core.fact_trips
                WHERE pickup_location_id IN (1,132,138)
                   OR dropoff_location_id IN (1,132,138)
            """).fetchone()[0]

            airport_mart_count = con.execute("""
                SELECT SUM(trip_records)
                FROM marts.airport_analytics
            """).fetchone()[0]

            if airport_fact_count != airport_mart_count:
                raise RuntimeError(
                    "Airport reconciliation failed."
                )

            print("Airport reconciliation: PASSED")

            accepted, rejected, total = con.execute("""
                SELECT
                    SUM(valid_records + warning_records),
                    SUM(rejected_records),
                    SUM(total_records)
                FROM marts.data_quality
            """).fetchone()

            quarantine_count = con.execute("""
                SELECT COUNT(*)
                FROM staging.stg_quarantine
            """).fetchone()[0]

            if (
                accepted != fact_count
                or rejected != quarantine_count
                or total != fact_count + quarantine_count
            ):
                raise RuntimeError(
                    "Quality reconciliation failed."
                )

            print("Quality reconciliation: PASSED")

            print(
                f"Total reconciled records: {total:,}"
            )

            con.execute("COMMIT")

        except Exception:
            con.execute("ROLLBACK")
            raise

        print("\nBusiness marts validation: PASSED")

        print(
            f"Execution time: "
            f"{perf_counter() - start:.2f} seconds"
        )

    finally:
        con.close()


if __name__ == "__main__":
    build_marts()
