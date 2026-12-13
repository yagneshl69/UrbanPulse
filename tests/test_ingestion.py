"""
Automated tests for the UrbanPulse ingestion module.
"""

import hashlib

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.ingestion import download_tlc as ingestion


def test_checksum(tmp_path):

    path = tmp_path / "sample.txt"

    content = b"UrbanPulse test data"

    path.write_bytes(content)

    expected = hashlib.sha256(content).hexdigest()

    assert ingestion.calculate_checksum(path) == expected


def test_valid_parquet(tmp_path):

    path = tmp_path / "valid.parquet"

    table = pa.table({
        "trip_id": [1, 2, 3]
    })

    pq.write_table(table, path)

    metadata = ingestion.validate_parquet(path)

    assert metadata.num_rows == 3
    assert metadata.num_columns == 1


def test_empty_parquet(tmp_path):

    path = tmp_path / "empty.parquet"

    table = pa.table({
        "trip_id": pa.array([], type=pa.int64())
    })

    pq.write_table(table, path)

    with pytest.raises(ValueError):
        ingestion.validate_parquet(path)


def test_corrupted_parquet(tmp_path):

    path = tmp_path / "corrupted.parquet"

    path.write_bytes(b"Not a valid Parquet file")

    with pytest.raises(pa.ArrowInvalid):
        ingestion.validate_parquet(path)


@pytest.mark.parametrize("month", [0, 13, -1])
def test_invalid_month(month):

    with pytest.raises(ValueError):
        ingestion.download_dataset(2024, month)


def test_invalid_year():

    with pytest.raises(ValueError):
        ingestion.download_dataset(2008, 1)


def test_existing_dataset_is_reused(
    tmp_path, monkeypatch
):

    monkeypatch.setattr(
        ingestion, "RAW_DIR", tmp_path
    )

    path = (
        tmp_path / "yellow_tripdata_2024-01.parquet"
    )

    pq.write_table(
        pa.table({"trip_id": [1, 2, 3]}),
        path
    )

    original_checksum = (
        ingestion.calculate_checksum(path)
    )

    def unexpected_network_call():
        pytest.fail(
            "Network should not be used for an existing file"
        )

    monkeypatch.setattr(
        ingestion,
        "create_session",
        unexpected_network_call
    )

    result = ingestion.download_dataset(2024, 1)

    assert result == path

    assert (
        ingestion.calculate_checksum(result)
        == original_checksum
    )
