"""Download the official NYC TLC taxi zone reference."""

from pathlib import Path

import pandas as pd

from src.ingestion.download_tlc import create_session


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REFERENCE_DIR = PROJECT_ROOT / "data" / "reference"

URL = (
    "https://d37ci6vzurychx.cloudfront.net/"
    "misc/taxi_zone_lookup.csv"
)


def validate_reference_file(path):

    df = pd.read_csv(path)

    required = {
        "LocationID",
        "Borough",
        "Zone",
        "service_zone"
    }

    if set(df.columns) != required:
        raise ValueError("Invalid reference schema.")

    keys = pd.to_numeric(
        df["LocationID"],
        errors="coerce"
    )

    if (
        len(df) != 265
        or keys.isna().any()
        or keys.duplicated().any()
        or set(keys) != set(range(1, 266))
    ):
        raise ValueError("Invalid reference keys.")

    return len(df)


def download_reference():

    REFERENCE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = (
        REFERENCE_DIR / "taxi_zone_lookup.csv"
    )

    if destination.exists():

        try:
            count = validate_reference_file(destination)

            print("Existing reference file reused.")
            print(f"Reference records: {count}")

            return destination

        except ValueError:
            print("Invalid existing file. Redownloading.")

    temporary = destination.with_suffix(".csv.part")

    try:

        with create_session() as session:

            response = session.get(
                URL,
                timeout=(10, 60)
            )

            response.raise_for_status()

            temporary.write_bytes(response.content)

        count = validate_reference_file(temporary)

        temporary.replace(destination)

        print("Reference download: PASSED")
        print(f"Reference records: {count}")

        return destination

    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    download_reference()
