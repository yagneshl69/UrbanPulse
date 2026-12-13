"""
UrbanPulse - NYC TLC Data Ingestion Module.

Downloads monthly Yellow Taxi trip records with
retry handling, logging, metadata validation,
checksums and idempotent execution.
"""

import argparse
import hashlib
import logging
from pathlib import Path
from time import perf_counter

import pyarrow.parquet as pq
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

BASE_URL = (
    "https://d37ci6vzurychx.cloudfront.net/trip-data"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("urbanpulse.ingestion")


def create_session():
    """Create an HTTP session with retry handling."""

    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    session = requests.Session()

    adapter = HTTPAdapter(max_retries=retry)

    session.mount("https://", adapter)

    return session


def calculate_checksum(file_path):
    """Calculate the SHA-256 checksum of a file."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def validate_parquet(file_path):
    """Validate readable Parquet metadata."""

    metadata = pq.read_metadata(file_path)

    if metadata.num_rows <= 0:
        raise ValueError("Dataset contains no records.")

    return metadata


def download_dataset(year, month):
    """Download and validate a monthly TLC dataset."""

    if not 1 <= month <= 12:
        raise ValueError("Month must be between 1 and 12.")

    if year < 2009:
        raise ValueError("Year must be 2009 or later.")

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    filename = (
        f"yellow_tripdata_{year}-{month:02d}.parquet"
    )

    url = f"{BASE_URL}/{filename}"

    destination = RAW_DIR / filename
    temporary_file = RAW_DIR / f"{filename}.part"

    start_time = perf_counter()

    logger.info("Starting ingestion: %s", filename)

    if destination.exists():
        try:
            metadata = validate_parquet(destination)

            logger.info(
                "Existing dataset is readable. "
                "Skipping download."
            )

            logger.info(
                "Records: %s",
                f"{metadata.num_rows:,}"
            )

            logger.info(
                "SHA-256: %s",
                calculate_checksum(destination)
            )

            return destination

        except Exception as error:
            logger.warning(
                "Existing dataset failed validation: %s",
                error
            )

    logger.info("Source URL: %s", url)

    try:
        with create_session() as session:
            with session.get(
                url,
                stream=True,
                timeout=(10, 120)
            ) as response:

                response.raise_for_status()

                with temporary_file.open("wb") as file:
                    for chunk in response.iter_content(
                        chunk_size=1024 * 1024
                    ):
                        if chunk:
                            file.write(chunk)

        metadata = validate_parquet(temporary_file)

        checksum = calculate_checksum(temporary_file)

        temporary_file.replace(destination)

        size_mb = (
            destination.stat().st_size / (1024 ** 2)
        )

        elapsed = perf_counter() - start_time

        logger.info("Download completed successfully.")
        logger.info("File: %s", destination.name)
        logger.info("File size: %.2f MiB", size_mb)

        logger.info(
            "Records: %s",
            f"{metadata.num_rows:,}"
        )

        logger.info("Columns: %d", metadata.num_columns)
        logger.info("SHA-256: %s", checksum)
        logger.info("Execution time: %.2f seconds", elapsed)

        return destination

    except Exception:
        logger.exception("Dataset ingestion failed.")

        temporary_file.unlink(missing_ok=True)

        raise


def main():
    parser = argparse.ArgumentParser(
        description="UrbanPulse NYC TLC data ingestion"
    )

    parser.add_argument(
        "--year",
        type=int,
        required=True
    )

    parser.add_argument(
        "--month",
        type=int,
        required=True
    )

    args = parser.parse_args()

    download_dataset(args.year, args.month)


if __name__ == "__main__":
    main()
