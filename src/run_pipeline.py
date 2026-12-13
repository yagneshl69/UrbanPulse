"""
UrbanPulse - End-to-End Pipeline Orchestrator.

Coordinates ingestion, PySpark processing,
quality auditing, warehouse construction and dbt.
"""

import argparse
import os
import subprocess
import sys
import uuid

from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from src.warehouse.connection import get_connection


ROOT = Path(__file__).resolve().parents[1]

PYTHON = sys.executable

DBT = Path(PYTHON).parent / "dbt"

DATABASE_PATH = (
    ROOT / "data" / "warehouse" / "urbanpulse.duckdb"
)

LOG_DIR = ROOT / "logs"


def run_step(name, command, log_file, env):

    start = perf_counter()

    print("\n" + "=" * 70, flush=True)
    print(f"RUNNING: {name}", flush=True)
    print("=" * 70, flush=True)

    with log_file.open("a", encoding="utf-8") as log:

        log.write(f"\nSTEP: {name}\n")
        log.flush()

        process = subprocess.Popen(
            [str(arg) for arg in command],
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)

        return_code = process.wait()

        elapsed = perf_counter() - start

        if return_code != 0:

            log.write(f"\nFAILED: {name}\n")

            raise RuntimeError(
                f"{name} failed with exit code "
                f"{return_code}"
            )

        log.write(
            f"\nSUCCESS: {name} ({elapsed:.2f}s)\n"
        )

    print(f"PASSED: {name} ({elapsed:.2f}s)")

    return elapsed


def record_start(run_id, source_month, started_at):

    con = get_connection()

    try:

        con.execute("""
            INSERT INTO audit.pipeline_runs (
                run_id,
                pipeline_name,
                source_month,
                started_at,
                status
            )
            VALUES (?, ?, ?, ?, 'RUNNING')
        """, [
            run_id,
            "UrbanPulse",
            source_month,
            started_at
        ])

    finally:
        con.close()


def record_finish(
    run_id,
    status,
    elapsed,
    counts=None,
    error=None
):

    counts = counts or (None, None, None)

    con = get_connection()

    try:

        con.execute("""
            UPDATE audit.pipeline_runs
            SET
                completed_at = ?,
                status = ?,
                execution_seconds = ?,
                input_records = ?,
                output_records = ?,
                rejected_records = ?,
                error_message = ?
            WHERE run_id = ?
        """, [
            datetime.now(timezone.utc),
            status,
            elapsed,
            *counts,
            error,
            run_id
        ])

    finally:
        con.close()


def run_pipeline(year, months, warehouse_only=False):

    run_id = str(uuid.uuid4())

    start = perf_counter()

    started_at = datetime.now(timezone.utc)

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    log_file = LOG_DIR / f"pipeline_{run_id}.log"

    env = os.environ.copy()

    env["URBANPULSE_DB_PATH"] = str(DATABASE_PATH)

    os.environ["URBANPULSE_DB_PATH"] = str(DATABASE_PATH)

    source_month = ",".join(
        f"{year}-{month:02d}" for month in months
    )

    audit_started = False

    steps_completed = []

    def execute(name, command):

        elapsed = run_step(
            name, command, log_file, env
        )

        steps_completed.append((name, elapsed))

    try:

        execute(
            "Initialize warehouse",
            [PYTHON, "-m",
             "src.warehouse.init_warehouse"]
        )

        record_start(
            run_id, source_month, started_at
        )

        audit_started = True

        execute(
            "Download reference data",
            [PYTHON, "-m",
             "src.ingestion.download_reference"]
        )

        execute(
            "Validate reference data",
            [PYTHON, "-m",
             "src.quality.validate_reference"]
        )

        if not warehouse_only:

            for month in months:

                execute(
                    f"Ingest {year}-{month:02d}",
                    [
                        PYTHON, "-m",
                        "src.ingestion.download_tlc",
                        "--year", str(year),
                        "--month", str(month)
                    ]
                )

                execute(
                    f"Transform {year}-{month:02d}",
                    [
                        PYTHON, "-m",
                        "src.processing.transform_trips",
                        "--year", str(year),
                        "--month", str(month)
                    ]
                )

        execute(
            "Audit data pipeline",
            [PYTHON, "-m",
             "src.quality.audit_pipeline"]
        )

        execute(
            "Build staging layer",
            [PYTHON, "-m",
             "src.warehouse.build_staging"]
        )

        execute(
            "Build dimensional model",
            [PYTHON, "-m",
             "src.warehouse.build_core"]
        )

        execute(
            "Build business marts",
            [PYTHON, "-m",
             "src.warehouse.build_marts"]
        )

        execute(
            "Build and test dbt models",
            [
                DBT, "build",
                "--project-dir", "analytics",
                "--profiles-dir", "analytics/config"
            ]
        )

        con = get_connection(read_only=True)

        try:

            counts = con.execute("""
                SELECT
                    SUM(total_records),
                    SUM(valid_records + warning_records),
                    SUM(rejected_records)
                FROM marts.data_quality
            """).fetchone()

        finally:
            con.close()

        elapsed = perf_counter() - start

        record_finish(
            run_id,
            "SUCCESS",
            elapsed,
            counts=counts
        )

        print("\n" + "=" * 70)
        print("URBANPULSE PIPELINE: SUCCESS")
        print("=" * 70)

        print(f"Run ID: {run_id}")
        print(f"Completed stages: {len(steps_completed)}")

        for name, seconds in steps_completed:
            print(f"{name:<35} {seconds:>8.2f}s")

        print(f"\nTotal classified records: {counts[0]:,}")
        print(f"Accepted records: {counts[1]:,}")
        print(f"Rejected records: {counts[2]:,}")
        print(f"Total execution time: {elapsed:.2f}s")
        print(f"Execution log: {log_file}")

    except BaseException as error:

        if audit_started:

            record_finish(
                run_id,
                "FAILED",
                perf_counter() - start,
                error=str(error)
            )

        print(f"\nPIPELINE FAILED: {error}")

        raise


def main():

    parser = argparse.ArgumentParser(
        description="UrbanPulse pipeline orchestrator"
    )

    parser.add_argument(
        "--year",
        type=int,
        default=2024
    )

    parser.add_argument(
        "--months",
        type=int,
        nargs="+",
        default=[1, 2]
    )

    parser.add_argument(
        "--warehouse-only",
        action="store_true",
        help="Reuse existing processed datasets"
    )

    args = parser.parse_args()

    if args.year < 2009:
        parser.error("Year must be 2009 or later.")

    if any(m not in range(1, 13) for m in args.months):
        parser.error("Months must be between 1 and 12.")

    run_pipeline(
        args.year,
        sorted(set(args.months)),
        args.warehouse_only
    )


if __name__ == "__main__":
    main()
