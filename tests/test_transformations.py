"""
Tests for UrbanPulse analytical feature engineering.
"""

from datetime import datetime

import pytest

from src.processing.transform_trips import (
    transform_dataset
)


RAW_SCHEMA = """
    VendorID int,
    tpep_pickup_datetime timestamp_ntz,
    tpep_dropoff_datetime timestamp_ntz,
    passenger_count long,
    trip_distance double,
    RatecodeID long,
    store_and_fwd_flag string,
    PULocationID int,
    DOLocationID int,
    payment_type long,
    fare_amount double,
    extra double,
    mta_tax double,
    tip_amount double,
    tolls_amount double,
    improvement_surcharge double,
    total_amount double,
    congestion_surcharge double,
    Airport_fee double
"""


BASE_TRIP = {
    "VendorID": 1,
    "tpep_pickup_datetime":
        datetime(2024, 1, 6, 10, 0),
    "tpep_dropoff_datetime":
        datetime(2024, 1, 6, 10, 30),
    "passenger_count": 2,
    "trip_distance": 10.0,
    "RatecodeID": 1,
    "store_and_fwd_flag": "N",
    "PULocationID": 132,
    "DOLocationID": 161,
    "payment_type": 1,
    "fare_amount": 20.0,
    "extra": 0.0,
    "mta_tax": 0.5,
    "tip_amount": 4.0,
    "tolls_amount": 0.0,
    "improvement_surcharge": 1.0,
    "total_amount": 25.5,
    "congestion_surcharge": 0.0,
    "Airport_fee": 0.0
}


def transform_sample(spark, overrides=None):

    record = BASE_TRIP.copy()

    if overrides:
        record.update(overrides)

    df = spark.createDataFrame(
        [record],
        schema=RAW_SCHEMA
    )

    return transform_dataset(
        df, "2024-01"
    ).first()


def test_column_normalization(spark):

    row = transform_sample(spark)

    assert row.vendor_id == 1
    assert row.pickup_location_id == 132
    assert row.dropoff_location_id == 161
    assert row.rate_code_id == 1


def test_temporal_features(spark):

    row = transform_sample(spark)

    assert row.pickup_year == 2024
    assert row.pickup_month == 1
    assert row.pickup_hour == 10
    assert row.pickup_day == "Saturday"
    assert row.is_weekend is True
    assert row.source_month == "2024-01"


def test_trip_duration(spark):

    row = transform_sample(spark)

    assert row.trip_duration_minutes == pytest.approx(30.0)


def test_average_speed(spark):

    row = transform_sample(spark)

    assert row.average_speed_mph == pytest.approx(20.0)


def test_fare_per_mile(spark):

    row = transform_sample(spark)

    assert row.fare_per_mile == pytest.approx(2.0)


def test_tip_percentage(spark):

    row = transform_sample(spark)

    assert row.tip_percentage == pytest.approx(20.0)


def test_zero_distance_safe_division(spark):

    row = transform_sample(
        spark,
        {"trip_distance": 0.0}
    )

    assert row.fare_per_mile is None
    assert row.average_speed_mph is None
    assert row.quality_status == "WARNING"


def test_zero_fare_safe_division(spark):

    row = transform_sample(
        spark,
        {"fare_amount": 0.0}
    )

    assert row.tip_percentage is None


def test_zero_duration_safe_division(spark):

    row = transform_sample(
        spark,
        {
            "tpep_dropoff_datetime":
                BASE_TRIP["tpep_pickup_datetime"]
        }
    )

    assert row.trip_duration_minutes == 0.0
    assert row.average_speed_mph is None
    assert "DQ004" in row.quality_flags
