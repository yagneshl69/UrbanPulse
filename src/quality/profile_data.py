"""
UrbanPulse - Exploratory Data Analysis and Data Profiling

Analyzes raw NYC TLC transportation data before
transformation and data quality validation.
"""

from pathlib import Path
from time import perf_counter

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "yellow_tripdata_2024-01.parquet"
)


def print_section(title):
    """Print a formatted report section."""
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def profile_dataset():
    """Generate a comprehensive dataset profiling report."""

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    start_time = perf_counter()

    print_section("1. DATASET OVERVIEW")

    df = pd.read_parquet(DATA_PATH)

    load_time = perf_counter() - start_time

    print(f"Dataset: {DATA_PATH.name}")
    print(f"Total records: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")
    print(f"Loading time: {load_time:.2f} seconds")

    memory_mb = df.memory_usage(deep=True).sum() / (1024 ** 2)

    print(f"Memory usage: {memory_mb:.2f} MiB")

    print_section("2. DATASET SCHEMA")

    print(df.dtypes.to_string())

    print_section("3. SAMPLE RECORDS")

    print(df.head(5).to_string(index=False))

    print_section("4. MISSING VALUE ANALYSIS")

    missing = pd.DataFrame({
        "missing_count": df.isna().sum(),
        "missing_percentage": (
            df.isna().mean() * 100
        ).round(4)
    })

    missing = missing.sort_values(
        "missing_count",
        ascending=False
    )

    print(missing.to_string())

    print_section("5. DUPLICATE RECORD ANALYSIS")

    duplicates = df.duplicated().sum()

    print(f"Exact duplicate rows: {duplicates:,}")
    print(
        f"Duplicate percentage: "
        f"{duplicates / len(df) * 100:.4f}%"
    )

    print_section("6. NUMERICAL STATISTICS")

    numerical_columns = [
        "passenger_count",
        "trip_distance",
        "fare_amount",
        "tip_amount",
        "total_amount"
    ]

    print(
        df[numerical_columns]
        .describe()
        .round(2)
        .to_string()
    )

    print_section("7. TEMPORAL ANALYSIS")

    pickup = df["tpep_pickup_datetime"]
    dropoff = df["tpep_dropoff_datetime"]

    print(f"Earliest pickup: {pickup.min()}")
    print(f"Latest pickup: {pickup.max()}")
    print(f"Earliest dropoff: {dropoff.min()}")
    print(f"Latest dropoff: {dropoff.max()}")

    duration = (
        dropoff - pickup
    ).dt.total_seconds() / 60

    print("\nTrip duration statistics (minutes):")
    print(duration.describe().round(2).to_string())

    print_section("8. POTENTIAL DATA QUALITY ISSUES")

    checks = {
        "Negative trip distance":
            df["trip_distance"] < 0,

        "Zero trip distance":
            df["trip_distance"] == 0,

        "Negative fare amount":
            df["fare_amount"] < 0,

        "Negative total amount":
            df["total_amount"] < 0,

        "Zero passenger count":
            df["passenger_count"] == 0,

        "Passenger count above 6":
            df["passenger_count"] > 6,

        "Non-positive trip duration":
            duration <= 0,

        "Trip duration above 24 hours":
            duration > 1440,

        "Pickup outside January 2024":
            pickup.notna() & (
                (pickup < pd.Timestamp("2024-01-01")) |
                (pickup >= pd.Timestamp("2024-02-01"))
            )
    }

    for name, condition in checks.items():
        count = condition.sum()
        percentage = count / len(df) * 100

        print(
            f"{name:<38} "
            f"{count:>10,} "
            f"({percentage:.4f}%)"
        )

    print_section("9. PAYMENT TYPE DISTRIBUTION")

    print(
        df["payment_type"]
        .value_counts(dropna=False)
        .to_string()
    )

    print_section("10. TOP 10 PICKUP LOCATIONS")

    print(
        df["PULocationID"]
        .value_counts()
        .head(10)
        .to_string()
    )

    print_section("PROFILING COMPLETED")

    elapsed = perf_counter() - start_time

    print(f"Records analyzed: {len(df):,}")
    print(f"Total execution time: {elapsed:.2f} seconds")
    print("Raw dataset preserved without modification.")


if __name__ == "__main__":
    profile_dataset()
