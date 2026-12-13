"""
UrbanPulse - Taxi Zone Reference Data Validation.

Validates the structure, primary keys and descriptive
attributes of the NYC TLC taxi zone lookup dataset.
"""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REFERENCE_PATH = (
    PROJECT_ROOT
    / "data"
    / "reference"
    / "taxi_zone_lookup.csv"
)

EXPECTED_COLUMNS = [
    "LocationID",
    "Borough",
    "Zone",
    "service_zone"
]


def validate_reference():

    if not REFERENCE_PATH.exists():
        raise FileNotFoundError(REFERENCE_PATH)

    df = pd.read_csv(REFERENCE_PATH)

    print("=" * 70)
    print("URBANPULSE - TAXI ZONE REFERENCE VALIDATION")
    print("=" * 70)

    print("\n1. DATASET OVERVIEW")

    print(f"Total records: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")

    print("\nColumn names:")
    print(df.columns.tolist())

    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(
            "Unexpected reference dataset schema."
        )

    if df.empty:
        raise ValueError("Reference dataset is empty.")

    print("\n2. PRIMARY KEY VALIDATION")

    ids = pd.to_numeric(
        df["LocationID"],
        errors="coerce"
    )

    missing_ids = ids.isna().sum()
    duplicate_ids = ids.duplicated().sum()
    invalid_ids = (
        (ids <= 0) |
        (ids % 1 != 0)
    ).sum()

    print(f"Missing or nonnumeric IDs: {missing_ids}")
    print(f"Duplicate IDs: {duplicate_ids}")
    print(f"Invalid IDs: {invalid_ids}")

    if missing_ids or duplicate_ids or invalid_ids:
        raise ValueError(
            "Reference primary key validation failed."
        )

    print(f"Minimum LocationID: {ids.min()}")
    print(f"Maximum LocationID: {ids.max()}")

    print("Primary key validation: PASSED")

    print("\n3. MISSING VALUE ANALYSIS")

    print(df.isna().sum().to_string())

    print("\n4. BOROUGH DISTRIBUTION")

    print(
        df["Borough"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\n5. SERVICE ZONE DISTRIBUTION")

    print(
        df["service_zone"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\n6. SAMPLE REFERENCE RECORDS")

    print(df.head(10).to_string(index=False))

    print("\n7. SPECIAL LOCATION IDENTIFIERS")

    print(
        df.loc[
            df["LocationID"].isin([264, 265])
        ].to_string(index=False)
    )

    print("\n8. SAMPLE BUSINESS LOCATIONS")

    print(
        df.loc[
            df["LocationID"].isin(
                [132, 138, 161, 237]
            )
        ].to_string(index=False)
    )

    print("\nREFERENCE PRIMARY KEY AND SCHEMA CHECKS PASSED")

    return df


if __name__ == "__main__":
    validate_reference()
