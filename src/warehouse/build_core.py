"""
UrbanPulse - Dimensional Model Builder.

Creates the core star schema and validates
dimension keys and fact relationships.
"""

from pathlib import Path
from time import perf_counter

from src.warehouse.connection import get_connection


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SQL_PATH = (
    PROJECT_ROOT
    / "sql"
    / "core"
    / "create_star_schema.sql"
)


def build_core():

    start = perf_counter()
    con = get_connection()

    try:
        print("=" * 70)
        print("URBANPULSE - DIMENSIONAL MODEL")
        print("=" * 70)

        con.execute("BEGIN TRANSACTION")

        try:
            con.execute(
                SQL_PATH.read_text(encoding="utf-8")
            )

            print("\n1. CORE OBJECTS")

            print(
                con.execute("""
                    SELECT table_name, table_type
                    FROM information_schema.tables
                    WHERE table_schema = 'core'
                    ORDER BY table_name
                """).fetchdf().to_string(index=False)
            )

            print("\n2. DIMENSION RECORD COUNTS")

            dimensions = {
                "dim_date": "date_key",
                "dim_location": "location_id",
                "dim_payment": "payment_type",
                "dim_time": "hour_key"
            }

            for table, key in dimensions.items():

                count, unique, nulls = con.execute(
                    f"""
                    SELECT
                        COUNT(*),
                        COUNT(DISTINCT {key}),
                        COUNT(*) FILTER (
                            WHERE {key} IS NULL
                        )
                    FROM core.{table}
                    """
                ).fetchone()

                print(
                    f"{table:<20}: {count:,} "
                    f"| unique={unique:,} "
                    f"| nulls={nulls:,}"
                )

                if count == 0 or count != unique or nulls:
                    raise RuntimeError(
                        f"Invalid dimension: {table}"
                    )

            print("\n3. FACT RECORD RECONCILIATION")

            staging_count = con.execute("""
                SELECT COUNT(*)
                FROM staging.stg_trips
            """).fetchone()[0]

            fact_count = con.execute("""
                SELECT COUNT(*)
                FROM core.fact_trips
            """).fetchone()[0]

            print(f"Staging records: {staging_count:,}")
            print(f"Fact records   : {fact_count:,}")

            if staging_count != fact_count:
                raise RuntimeError(
                    "Fact reconciliation failed."
                )

            print("\n4. FACT-DIMENSION RELATIONSHIPS")

            relationships = [
                ("date_key", "dim_date", "date_key"),
                ("hour_key", "dim_time", "hour_key"),
                ("payment_type", "dim_payment",
                 "payment_type"),
                ("pickup_location_id", "dim_location",
                 "location_id"),
                ("dropoff_location_id", "dim_location",
                 "location_id")
            ]

            for fact_key, dimension, dim_key in relationships:

                unmatched = con.execute(
                    f"""
                    SELECT COUNT(*)
                    FROM core.fact_trips AS f
                    LEFT JOIN core.{dimension} AS d
                        ON f.{fact_key} = d.{dim_key}
                    WHERE d.{dim_key} IS NULL
                    """
                ).fetchone()[0]

                print(
                    f"{fact_key:<25}: "
                    f"{unmatched:,} unmatched"
                )

                if unmatched:
                    raise RuntimeError(
                        f"Relationship failed: {fact_key}"
                    )

            print("\n5. FINANCIAL RECONCILIATION")

            financials = con.execute("""
                SELECT
                    ROUND(SUM(
                        positive_recorded_amount
                    ), 2) AS positive_amount,

                    ROUND(SUM(
                        negative_recorded_amount
                    ), 2) AS negative_amount,

                    ROUND(SUM(
                        net_recorded_amount
                    ), 2) AS net_amount,

                    COUNT(*) FILTER (
                        WHERE net_recorded_amount IS NULL
                    ) AS missing_amounts

                FROM core.fact_trips
            """).fetchdf()

            print(financials.to_string(index=False))

            difference = con.execute("""
                SELECT ABS(
                    SUM(positive_recorded_amount)
                    + SUM(negative_recorded_amount)
                    - SUM(net_recorded_amount)
                )
                FROM core.fact_trips
            """).fetchone()[0]

            if difference is None or difference > 0.01:
                raise RuntimeError(
                    "Financial reconciliation failed."
                )

            print("\n6. SPECIAL LOCATION CATEGORIES")

            print(
                con.execute("""
                    SELECT *
                    FROM core.dim_location
                    WHERE location_id IN (264, 265)
                    ORDER BY location_id
                """).fetchdf().to_string(index=False)
            )

            con.execute("COMMIT")

        except Exception:
            con.execute("ROLLBACK")
            raise

        print("\nStar schema validation: PASSED")

        print(
            f"Execution time: "
            f"{perf_counter() - start:.2f} seconds"
        )

    finally:
        con.close()


if __name__ == "__main__":
    build_core()
