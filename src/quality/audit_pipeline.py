"""
UrbanPulse - Pipeline Integrity Audit.

Verifies record reconciliation, partition integrity
and quality classification across processed datasets.
"""

from pathlib import Path
from time import perf_counter

import pyarrow.parquet as pq

from pyspark.sql import functions as F

from src.processing.spark_session import create_spark_session


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
SILVER_DIR = PROJECT_ROOT / "data" / "processed"
QUARANTINE_DIR = PROJECT_ROOT / "data" / "rejected"


def require(condition, message):
    """Raise an error when an integrity check fails."""

    if not condition:
        raise RuntimeError(message)


def audit_pipeline(spark):

    start = perf_counter()

    print("=" * 70)
    print("URBANPULSE - PIPELINE INTEGRITY AUDIT")
    print("=" * 70)

    raw_counts = {}

    for path in sorted(
        RAW_DIR.glob("yellow_tripdata_*.parquet")
    ):

        period = path.stem.replace(
            "yellow_tripdata_", ""
        )

        raw_counts[period] = (
            pq.read_metadata(path).num_rows
        )

    require(
        bool(raw_counts),
        "No raw datasets found."
    )

    silver = spark.read.parquet(str(SILVER_DIR))

    quarantine = spark.read.parquet(
        str(QUARANTINE_DIR)
    )

    require(
        "source_month" in silver.columns,
        "Silver partition column is missing."
    )

    require(
        "source_month" in quarantine.columns,
        "Quarantine partition column is missing."
    )

    print("\n1. SILVER DATASET SCHEMA")

    silver.printSchema()

    print("\n2. MONTHLY QUALITY DISTRIBUTION")

    combined = silver.unionByName(quarantine)

    summary = (
        combined
        .groupBy("source_month", "quality_status")
        .count()
        .orderBy("source_month", "quality_status")
    )

    summary.show(truncate=False)

    print("\n3. MONTHLY RECORD RECONCILIATION")

    silver_counts = {
        row["source_month"]: row["count"]
        for row in silver.groupBy(
            "source_month"
        ).count().collect()
    }

    quarantine_counts = {
        row["source_month"]: row["count"]
        for row in quarantine.groupBy(
            "source_month"
        ).count().collect()
    }

    output_months = (
        set(silver_counts) |
        set(quarantine_counts)
    )

    require(
        output_months == set(raw_counts),
        "Raw and output month sets do not match."
    )

    total_raw = 0
    total_silver = 0
    total_quarantine = 0

    for period, raw_count in raw_counts.items():

        silver_count = silver_counts.get(period, 0)

        rejected_count = quarantine_counts.get(
            period, 0
        )

        require(
            raw_count == silver_count + rejected_count,
            f"Reconciliation failed for {period}."
        )

        print(f"\nMonth: {period}")
        print(f"Raw:        {raw_count:,}")
        print(f"Silver:     {silver_count:,}")
        print(f"Quarantine: {rejected_count:,}")
        print("Reconciliation: PASSED")

        total_raw += raw_count
        total_silver += silver_count
        total_quarantine += rejected_count

    print("\n4. QUALITY CLASSIFICATION CHECKS")

    invalid_silver = silver.filter(
        F.col("quality_status").isNull() |
        (~F.col("quality_status").isin(
            "VALID", "WARNING"
        )) |
        F.col("rejection_reasons").isNull() |
        (F.size("rejection_reasons") != 0)
    ).count()

    invalid_quarantine = quarantine.filter(
        F.col("quality_status").isNull() |
        (F.col("quality_status") != "REJECTED") |
        F.col("rejection_reasons").isNull() |
        (F.size("rejection_reasons") <= 0)
    ).count()

    inconsistent_flags = combined.filter(
        F.col("quality_flags").isNull() |
        F.col("warning_reasons").isNull() |
        F.col("rejection_reasons").isNull() |
        F.col("quality_flag_count").isNull() |
        (
            F.col("quality_flag_count")
            != F.size("quality_flags")
        ) |
        (
            F.size("quality_flags")
            != (
                F.size("warning_reasons") +
                F.size("rejection_reasons")
            )
        ) |
        (
            F.col("quality_status").eqNullSafe("VALID") &
            (F.size("quality_flags") != 0)
        ) |
        (
            F.col("quality_status").eqNullSafe("WARNING") &
            (F.size("warning_reasons") <= 0)
        )
    ).count()

    print(f"Invalid Silver classifications: {invalid_silver}")
    print(f"Invalid Quarantine classifications: {invalid_quarantine}")
    print(f"Inconsistent quality flags: {inconsistent_flags}")

    require(
        invalid_silver == 0,
        "Invalid Silver records detected."
    )

    require(
        invalid_quarantine == 0,
        "Invalid Quarantine records detected."
    )

    require(
        inconsistent_flags == 0,
        "Inconsistent quality flags detected."
    )

    print("\n5. QUARANTINE REASON DISTRIBUTION")

    (
        quarantine
        .select(
            "source_month",
            F.explode(
                "rejection_reasons"
            ).alias("rule_id")
        )
        .groupBy("source_month", "rule_id")
        .count()
        .orderBy("source_month", "rule_id")
        .show(50, truncate=False)
    )

    print("\n6. SAMPLE QUARANTINED RECORDS")

    quarantine.select(
        "source_month",
        "pickup_datetime",
        "dropoff_datetime",
        "trip_distance",
        "trip_duration_minutes",
        "rejection_reasons"
    ).show(10, truncate=False)

    print("\n7. OVERALL PIPELINE SUMMARY")

    print(f"Total raw records:        {total_raw:,}")
    print(f"Total Silver records:     {total_silver:,}")
    print(f"Total Quarantine records: {total_quarantine:,}")

    print(
        f"Acceptance rate: "
        f"{total_silver / total_raw * 100:.4f}%"
    )

    print(
        f"Rejection rate: "
        f"{total_quarantine / total_raw * 100:.4f}%"
    )

    print(
        f"Unaccounted records: "
        f"{total_raw - total_silver - total_quarantine:,}"
    )

    print(
        f"Audit execution time: "
        f"{perf_counter() - start:.2f} seconds"
    )

    print("\nALL PIPELINE INTEGRITY CHECKS PASSED")


def main():

    spark = create_spark_session(
        "UrbanPulse-Pipeline-Audit"
    )

    try:
        audit_pipeline(spark)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
