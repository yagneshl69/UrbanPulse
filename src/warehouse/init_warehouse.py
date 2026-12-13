"""
UrbanPulse - Warehouse Initialization.

Creates the persistent analytical database,
logical schemas and pipeline audit table.
"""

from pathlib import Path
from time import perf_counter

from src.warehouse.connection import get_connection


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SQL_PATH = (
    PROJECT_ROOT
    / "sql"
    / "init_warehouse.sql"
)


def initialize_warehouse():

    start = perf_counter()

    connection = get_connection()

    try:

        print("=" * 70)
        print("URBANPULSE - WAREHOUSE INITIALIZATION")
        print("=" * 70)

        sql = SQL_PATH.read_text(
            encoding="utf-8"
        )

        connection.execute("BEGIN TRANSACTION")

        try:
            connection.execute(sql)
            connection.execute("COMMIT")

        except Exception:
            connection.execute("ROLLBACK")
            raise

        print("\n1. DATABASE INFORMATION")

        print(
            connection.execute("""
                SELECT
                    database_name,
                    path
                FROM duckdb_databases()
                WHERE NOT internal
            """).fetchdf().to_string(index=False)
        )

        print("\n2. WAREHOUSE SCHEMAS")

        schemas = connection.execute("""
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name IN (
                'staging',
                'core',
                'marts',
                'audit'
            )
            ORDER BY schema_name
        """).fetchall()

        for schema in schemas:
            print(schema[0])

        expected = {
            "staging",
            "core",
            "marts",
            "audit"
        }

        actual = {
            row[0] for row in schemas
        }

        if actual != expected:
            raise RuntimeError(
                "Warehouse schema validation failed."
            )

        print("\nSchema validation: PASSED")

        print("\n3. AUDIT TABLE STRUCTURE")

        print(
            connection.execute("""
                DESCRIBE audit.pipeline_runs
            """).fetchdf().to_string(index=False)
        )

        print("\n4. AUDIT RECORD COUNT")

        count = connection.execute("""
            SELECT COUNT(*)
            FROM audit.pipeline_runs
        """).fetchone()[0]

        print(f"Audit records: {count:,}")

        print(
            "\nWarehouse initialization: PASSED"
        )

        print(
            f"Execution time: "
            f"{perf_counter() - start:.2f} seconds"
        )

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_warehouse()
