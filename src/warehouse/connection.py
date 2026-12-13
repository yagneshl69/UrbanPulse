"""
UrbanPulse - Analytical Warehouse Connection.

Provides a centralized DuckDB connection
for warehouse initialization, transformations,
auditing and analytical queries.
"""

import os
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "warehouse"
    / "urbanpulse.duckdb"
)


def get_connection(read_only=False):

    database_path = Path(
        os.getenv(
            "URBANPULSE_DB_PATH",
            str(DEFAULT_DATABASE_PATH)
        )
    ).expanduser().resolve()

    if not read_only:
        database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    connection = duckdb.connect(
        str(database_path),
        read_only=read_only
    )

    connection.execute("SET threads = 2")

    connection.execute(
        "SET memory_limit = '2GB'"
    )

    return connection
