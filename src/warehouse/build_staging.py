"""
UrbanPulse - Staging Layer Builder.

Registers validated Parquet datasets and
reference data as persistent DuckDB views.
"""

from pathlib import Path
from time import perf_counter

from src.warehouse.connection import get_connection


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SQL_PATH = (
    PROJECT_ROOT
    / "sql"
    / "staging"
    / "create_staging_views.sql"
)

SILVER_DIR = PROJECT_ROOT / "data" / "processed"

QUARANTINE_DIR = PROJECT_ROOT / "data" / "rejected"

REFERENCE_PATH = (
    PROJECT_ROOT
    / "data"
    / "reference"
    / "taxi_zone_lookup.csv"
)


def build_staging():

    start = perf_counter()

    if not list(SILVER_DIR.glob("*/*.parquet")):
        raise FileNotFoundError(
            "Silver Parquet files not found."
        )

    if not list(QUARANTINE_DIR.glob("*/*.parquet")):
        raise FileNotFoundError(
            "Quarantine Parquet files not found."
        )

    if not REFERENCE_PATH.is_file():
        raise FileNotFoundError(REFERENCE_PATH)

    sql = SQL_PATH.read_text(encoding="utf-8")

    paths = {
        "__SILVER_PATH__": (
            SILVER_DIR / "*" / "*.parquet"
        ),
        "__QUARANTINE_PATH__": (
            QUARANTINE_DIR / "*" / "*.parquet"
        ),
        "__REFERENCE_PATH__": REFERENCE_PATH
    }

    for placeholder, path in paths.items():
        escaped_path = str(path).replace("'", "''")
        sql = sql.replace(placeholder, escaped_path)

    con = get_connection()

    try:

        print("=" * 70)
        print("URBANPULSE - STAGING LAYER")
        print("=" * 70)

        con.execute("BEGIN TRANSACTION")

        try:

            con.execute(sql)

            print("\n1. STAGING OBJECTS")

            print(
                con.execute("""
                    SELECT
                        table_schema,
                        table_name,
                        table_type
                    FROM information_schema.tables
                    WHERE table_schema = 'staging'
                    ORDER BY table_name
                """).fetchdf().to_string(index=False)
            )

            print("\n2. STAGING RECORD COUNTS")

            counts = con.execute("""
                SELECT
                    'Silver trips' AS dataset,
                    COUNT(*) AS records
                FROM staging.stg_trips

                UNION ALL

                SELECT
                    'Quarantine',
                    COUNT(*)
                FROM staging.stg_quarantine

                UNION ALL

                SELECT
                    'Taxi zones',
                    COUNT(*)
                FROM staging.stg_taxi_zones
            """).fetchdf()

            print(counts.to_string(index=False))

            silver_count = con.execute("""
                SELECT COUNT(*)
                FROM staging.stg_trips
            """).fetchone()[0]

            quarantine_count = con.execute("""
                SELECT COUNT(*)
                FROM staging.stg_quarantine
            """).fetchone()[0]

            zone_count = con.execute("""
                SELECT COUNT(*)
                FROM staging.stg_taxi_zones
            """).fetchone()[0]

            if silver_count == 0:
                raise RuntimeError(
                    "Silver dataset is empty."
                )

            if zone_count != 265:
                raise RuntimeError(
                    "Unexpected taxi zone count."
                )

            print("\n3. MONTHLY RECORD DISTRIBUTION")

            print(
                con.execute("""
                    SELECT
                        source_month,
                        COUNT(*) AS trip_records
                    FROM staging.stg_trips
                    GROUP BY source_month
                    ORDER BY source_month
                """).fetchdf().to_string(index=False)
            )

            print("\n4. REFERENCE KEY VALIDATION")

            duplicate_keys = con.execute("""
                SELECT COUNT(*)
                FROM (
                    SELECT location_id
                    FROM staging.stg_taxi_zones
                    GROUP BY location_id
                    HAVING COUNT(*) > 1
                )
            """).fetchone()[0]

            null_keys = con.execute("""
                SELECT COUNT(*)
                FROM staging.stg_taxi_zones
                WHERE location_id IS NULL
            """).fetchone()[0]

            print(f"Duplicate keys: {duplicate_keys}")
            print(f"Null keys: {null_keys}")

            if duplicate_keys or null_keys:
                raise RuntimeError(
                    "Reference key validation failed."
                )

            print("\n5. REFERENTIAL INTEGRITY")

            unmatched_pickups = con.execute("""
                SELECT COUNT(*)
                FROM staging.stg_trips AS t
                LEFT JOIN staging.stg_taxi_zones AS z
                    ON t.pickup_location_id = z.location_id
                WHERE z.location_id IS NULL
            """).fetchone()[0]

            unmatched_dropoffs = con.execute("""
                SELECT COUNT(*)
                FROM staging.stg_trips AS t
                LEFT JOIN staging.stg_taxi_zones AS z
                    ON t.dropoff_location_id = z.location_id
                WHERE z.location_id IS NULL
            """).fetchone()[0]

            print(
                f"Unmatched pickup locations: "
                f"{unmatched_pickups:,}"
            )

            print(
                f"Unmatched dropoff locations: "
                f"{unmatched_dropoffs:,}"
            )

            if unmatched_pickups or unmatched_dropoffs:
                raise RuntimeError(
                    "Referential integrity check failed."
                )

            print("\n6. SPECIAL LOCATION RECORDS")

            print(
                con.execute("""
                    SELECT *
                    FROM staging.stg_taxi_zones
                    WHERE location_id IN (264, 265)
                    ORDER BY location_id
                """).fetchdf().to_string(index=False)
            )

            print("\n7. STAGING SUMMARY")

            print(f"Silver records: {silver_count:,}")
            print(
                f"Quarantine records: "
                f"{quarantine_count:,}"
            )
            print(
                f"Total classified records: "
                f"{silver_count + quarantine_count:,}"
            )

            con.execute("COMMIT")

        except Exception:
            con.execute("ROLLBACK")
            raise

        print("\nStaging layer validation: PASSED")

        print(
            f"Execution time: "
            f"{perf_counter() - start:.2f} seconds"
        )

    finally:
        con.close()


if __name__ == "__main__":
    build_staging()
