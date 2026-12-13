"""
UrbanPulse - PySpark Transportation Transformation Pipeline.

Transforms raw NYC TLC Parquet datasets into
validated Silver and Quarantine datasets.
"""

import argparse
from pathlib import Path
from time import perf_counter

from pyspark import StorageLevel
from pyspark.sql import functions as F

from src.processing.spark_session import create_spark_session
from src.quality.validation_rules import apply_quality_rules


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
SILVER_DIR = PROJECT_ROOT / "data" / "processed"
QUARANTINE_DIR = PROJECT_ROOT / "data" / "rejected"


COLUMN_MAPPING = {
    "VendorID": "vendor_id",
    "tpep_pickup_datetime": "pickup_datetime",
    "tpep_dropoff_datetime": "dropoff_datetime",
    "RatecodeID": "rate_code_id",
    "PULocationID": "pickup_location_id",
    "DOLocationID": "dropoff_location_id",
    "Airport_fee": "airport_fee"
}


def transform_dataset(df, source_month):
    """Normalize schema and derive analytical features."""

    for old_name, new_name in COLUMN_MAPPING.items():
        df = df.withColumnRenamed(old_name, new_name)

    df = (
        df
        .withColumn(
            "source_month",
            F.lit(source_month)
        )
        .withColumn(
            "pickup_date",
            F.to_date("pickup_datetime")
        )
        .withColumn(
            "pickup_hour",
            F.hour("pickup_datetime")
        )
        .withColumn(
            "pickup_day",
            F.date_format("pickup_datetime", "EEEE")
        )
        .withColumn(
            "pickup_year",
            F.year("pickup_datetime")
        )
        .withColumn(
            "pickup_month",
            F.month("pickup_datetime")
        )
        .withColumn(
            "is_weekend",
            F.dayofweek("pickup_datetime").isin(1, 7)
        )
        .withColumn(
            "trip_duration_minutes",
            F.timestamp_diff(
                "MICROSECOND",
                F.col("pickup_datetime"),
                F.col("dropoff_datetime")
            ) / 60000000.0
        )
        .withColumn(
            "average_speed_mph",
            F.when(
                (F.col("trip_duration_minutes") > 0) &
                (F.col("trip_distance") > 0),
                F.try_divide(
                    F.col("trip_distance") * 60,
                    F.col("trip_duration_minutes")
                )
            )
        )
        .withColumn(
            "fare_per_mile",
            F.when(
                (F.col("trip_distance") > 0) &
                (F.col("fare_amount") >= 0),
                F.try_divide(
                    F.col("fare_amount"),
                    F.col("trip_distance")
                )
            )
        )
        .withColumn(
            "tip_percentage",
            F.when(
                (F.col("fare_amount") > 0) &
                (F.col("tip_amount") >= 0),
                F.try_divide(
                    F.col("tip_amount") * 100,
                    F.col("fare_amount")
                )
            )
        )
    )

    return apply_quality_rules(df)


def process_month(spark, year, month):
    """Process one monthly dataset."""

    start_time = perf_counter()

    period = f"{year}-{month:02d}"

    source_file = (
        RAW_DIR / f"yellow_tripdata_{period}.parquet"
    )

    if not source_file.exists():
        raise FileNotFoundError(source_file)

    print("\n" + "=" * 70)
    print(f"URBANPULSE TRANSFORMATION: {period}")
    print("=" * 70)

    raw_df = spark.read.parquet(str(source_file))

    input_count = raw_df.count()

    print(f"Input records: {input_count:,}")

    transformed = transform_dataset(
        raw_df, period
    ).persist(StorageLevel.MEMORY_AND_DISK)

    try:
        summary = (
            transformed
            .groupBy("quality_status")
            .count()
            .collect()
        )

        counts = {
            row["quality_status"]: row["count"]
            for row in summary
        }

        valid = counts.get("VALID", 0)
        warning = counts.get("WARNING", 0)
        rejected = counts.get("REJECTED", 0)

        accepted = valid + warning

        print("\nDATA QUALITY SUMMARY")

        for status, count in [
            ("VALID", valid),
            ("WARNING", warning),
            ("REJECTED", rejected)
        ]:
            print(
                f"{status:<12}: {count:>10,} "
                f"({count / input_count * 100:.4f}%)"
            )

        if input_count != accepted + rejected:
            raise RuntimeError(
                "Record count reconciliation failed."
            )

        print("\nRULE VIOLATION COUNTS")

        (
            transformed
            .select(
                F.explode("quality_flags").alias("rule_id")
            )
            .groupBy("rule_id")
            .count()
            .orderBy("rule_id")
            .show(30, truncate=False)
        )

        silver = transformed.filter(
            F.col("quality_status") != "REJECTED"
        )

        quarantine = transformed.filter(
            F.col("quality_status") == "REJECTED"
        )

        silver_path = SILVER_DIR / f"source_month={period}"

        quarantine_path = (
            QUARANTINE_DIR / f"source_month={period}"
        )

        print("\nWriting Silver dataset...")

        (
            silver
            .drop("source_month")
            .write
            .mode("overwrite")
            .parquet(str(silver_path))
        )

        print("Writing Quarantine dataset...")

        (
            quarantine
            .drop("source_month")
            .write
            .mode("overwrite")
            .parquet(str(quarantine_path))
        )

        silver_count = spark.read.parquet(
            str(silver_path)
        ).count()

        quarantine_count = spark.read.parquet(
            str(quarantine_path)
        ).count()

        if (
            silver_count != accepted
            or quarantine_count != rejected
            or silver_count + quarantine_count != input_count
        ):
            raise RuntimeError(
                "Written dataset reconciliation failed."
            )

        print("\nFINAL RECONCILIATION")
        print(f"Raw records       : {input_count:,}")
        print(f"Silver records    : {silver_count:,}")
        print(f"Quarantine records: {quarantine_count:,}")

        print(
            f"Acceptance rate   : "
            f"{accepted / input_count * 100:.4f}%"
        )

        print("Record reconciliation: PASSED")

        print(
            f"Execution time: "
            f"{perf_counter() - start_time:.2f} seconds"
        )

    finally:
        transformed.unpersist()


def main():

    parser = argparse.ArgumentParser(
        description="UrbanPulse Spark transformation"
    )

    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--month", type=int, required=True)

    args = parser.parse_args()

    if not 1 <= args.month <= 12:
        parser.error("Month must be between 1 and 12.")

    spark = create_spark_session(
        "UrbanPulse-Transformation"
    )

    try:
        process_month(spark, args.year, args.month)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
