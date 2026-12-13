"""
UrbanPulse - Data Quality Investigation.

Investigates missing values, unusual transactions,
temporal anomalies and numerical outliers across
monthly NYC TLC datasets.
"""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def section(title):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def investigate_dataset(path):

    df = pd.read_parquet(path)

    total = len(df)

    period = path.stem.replace(
        "yellow_tripdata_", ""
    )

    month_start = pd.Timestamp(f"{period}-01")
    month_end = month_start + pd.offsets.MonthBegin(1)

    section(f"DATA QUALITY INVESTIGATION: {period}")

    print(f"Total records: {total:,}")

    # 1. Missing value relationships

    section("1. MISSING VALUE RELATIONSHIPS")

    missing_columns = [
        "passenger_count",
        "RatecodeID",
        "store_and_fwd_flag",
        "Airport_fee",
        "congestion_surcharge"
    ]

    missing_mask = df[missing_columns].isna()

    all_missing = missing_mask.all(axis=1)
    any_missing = missing_mask.any(axis=1)

    payment_zero = df["payment_type"].eq(0)

    print(
        f"All five fields missing: "
        f"{all_missing.sum():,}"
    )

    print(
        f"At least one field missing: "
        f"{any_missing.sum():,}"
    )

    print(
        f"Payment type 0: "
        f"{payment_zero.sum():,}"
    )

    print(
        f"All five missing AND payment type 0: "
        f"{(all_missing & payment_zero).sum():,}"
    )

    print(
        f"Missing passenger count but payment not 0: "
        f"{(df['passenger_count'].isna() & ~payment_zero).sum():,}"
    )

    print("\nMissing passenger count by payment type:")

    print(pd.crosstab(
        df["payment_type"],
        df["passenger_count"].isna()
    ).to_string())

    # 2. Negative transaction investigation

    section("2. NEGATIVE TRANSACTION ANALYSIS")

    negative_fare = df["fare_amount"].lt(0)
    negative_total = df["total_amount"].lt(0)

    print(f"Negative fares: {negative_fare.sum():,}")
    print(f"Negative totals: {negative_total.sum():,}")

    print(
        f"Both fare and total negative: "
        f"{(negative_fare & negative_total).sum():,}"
    )

    print("\nNegative fares by payment type:")

    print(
        df.loc[negative_fare, "payment_type"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\nSample negative transactions:")

    print(
        df.loc[negative_fare, [
            "payment_type",
            "trip_distance",
            "fare_amount",
            "total_amount"
        ]]
        .head(10)
        .to_string(index=False)
    )

    # 3. Distance outlier investigation

    section("3. TRIP DISTANCE OUTLIERS")

    distance = df["trip_distance"]

    print("Distance percentiles (miles):")

    print(
        distance.quantile([
            0.50,
            0.90,
            0.95,
            0.99,
            0.999,
            1.0
        ]).to_string()
    )

    for threshold in [50, 100, 200, 500, 1000]:

        count = distance.gt(threshold).sum()

        print(
            f"Distance above {threshold:>4} miles: "
            f"{count:>8,}"
        )

    print("\nFive largest trip distances:")

    print(
        df.nlargest(5, "trip_distance")[[
            "tpep_pickup_datetime",
            "tpep_dropoff_datetime",
            "trip_distance",
            "fare_amount",
            "total_amount"
        ]].to_string(index=False)
    )

    # 4. Temporal investigation

    section("4. TEMPORAL ANOMALIES")

    pickup = df["tpep_pickup_datetime"]
    dropoff = df["tpep_dropoff_datetime"]

    duration = (
        dropoff - pickup
    ).dt.total_seconds() / 60

    outside_month = pickup.notna() & (
        (pickup < month_start) |
        (pickup >= month_end)
    )

    print(
        f"Missing pickup timestamp: "
        f"{pickup.isna().sum():,}"
    )

    print(
        f"Missing dropoff timestamp: "
        f"{dropoff.isna().sum():,}"
    )

    print(
        f"Negative duration: "
        f"{duration.lt(0).sum():,}"
    )

    print(
        f"Zero duration: "
        f"{duration.eq(0).sum():,}"
    )

    print(
        f"Duration above 24 hours: "
        f"{duration.gt(1440).sum():,}"
    )

    print(
        f"Pickup outside source month: "
        f"{outside_month.sum():,}"
    )

    print("\nSample out-of-period records:")

    print(
        df.loc[outside_month, [
            "tpep_pickup_datetime",
            "tpep_dropoff_datetime",
            "trip_distance",
            "total_amount"
        ]]
        .head(10)
        .to_string(index=False)
    )

    # 5. Zero distance investigation

    section("5. ZERO DISTANCE TRANSACTIONS")

    zero_distance = distance.eq(0)

    print(
        f"Zero distance records: "
        f"{zero_distance.sum():,}"
    )

    print(
        f"Zero distance with positive fare: "
        f"{(zero_distance & df['fare_amount'].gt(0)).sum():,}"
    )

    print(
        f"Zero distance with positive duration: "
        f"{(zero_distance & duration.gt(0)).sum():,}"
    )

    # 6. Preliminary quality summary

    section("6. PRELIMINARY QUALITY SUMMARY")

    checks = {
        "Missing passenger count":
            df["passenger_count"].isna(),

        "Zero distance":
            zero_distance,

        "Distance above 200 miles":
            distance.gt(200),

        "Negative fare":
            negative_fare,

        "Negative total":
            negative_total,

        "Non-positive duration":
            duration.le(0),

        "Duration above 24 hours":
            duration.gt(1440),

        "Pickup outside source month":
            outside_month,

        "Exact duplicate":
            df.duplicated()
    }

    flags = pd.DataFrame(checks)

    for name in flags.columns:

        count = flags[name].sum()

        print(
            f"{name:<32} "
            f"{count:>10,} "
            f"({count / total * 100:.4f}%)"
        )

    affected = flags.any(axis=1).sum()

    print(
        f"\nUnique records with at least one flag: "
        f"{affected:,}"
    )

    print(
        f"Records without these flags: "
        f"{total - affected:,}"
    )

    print(
        f"Flagged record percentage: "
        f"{affected / total * 100:.4f}%"
    )

    print("\nRaw data remains unchanged.")


def main():

    files = sorted(
        RAW_DIR.glob("yellow_tripdata_*.parquet")
    )

    if not files:
        raise FileNotFoundError(
            "No raw TLC datasets found."
        )

    for path in files:
        investigate_dataset(path)

    section("ALL DATA QUALITY INVESTIGATIONS COMPLETED")


if __name__ == "__main__":
    main()
