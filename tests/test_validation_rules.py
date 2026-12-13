"""
Unit tests for all implemented data quality rules.
"""

from datetime import datetime

import pytest

from src.quality.validation_rules import (
    apply_quality_rules
)


SCHEMA = """
    pickup_datetime timestamp_ntz,
    dropoff_datetime timestamp_ntz,
    trip_distance double,
    trip_duration_minutes double,
    passenger_count long,
    payment_type long,
    fare_amount double,
    total_amount double,
    rate_code_id long,
    source_month string
"""


BASE_RECORD = {
    "pickup_datetime": datetime(2024, 1, 15, 10, 0),
    "dropoff_datetime": datetime(2024, 1, 15, 10, 15),
    "trip_distance": 5.0,
    "trip_duration_minutes": 15.0,
    "passenger_count": 2,
    "payment_type": 1,
    "fare_amount": 15.0,
    "total_amount": 20.0,
    "rate_code_id": 1,
    "source_month": "2024-01"
}


def evaluate(spark, overrides=None):

    record = BASE_RECORD.copy()

    if overrides:
        record.update(overrides)

    df = spark.createDataFrame(
        [record],
        schema=SCHEMA
    )

    return apply_quality_rules(df).first()


def test_valid_record(spark):

    row = evaluate(spark)

    assert row.quality_status == "VALID"
    assert row.quality_flags == []
    assert row.quality_flag_count == 0


@pytest.mark.parametrize(
    "overrides, rule_id, expected_status",
    [
        (
            {"pickup_datetime": None},
            "DQ001", "REJECTED"
        ),
        (
            {"dropoff_datetime": None},
            "DQ002", "REJECTED"
        ),
        (
            {"trip_duration_minutes": -5.0},
            "DQ003", "REJECTED"
        ),
        (
            {"trip_duration_minutes": 0.0},
            "DQ004", "WARNING"
        ),
        (
            {"trip_distance": -2.0},
            "DQ005", "REJECTED"
        ),
        (
            {"trip_distance": 0.0},
            "DQ006", "WARNING"
        ),
        (
            {"trip_distance": 201.0},
            "DQ007", "REJECTED"
        ),
        (
            {"trip_distance": 100.0},
            "DQ008", "WARNING"
        ),
        (
            {"passenger_count": None},
            "DQ009", "WARNING"
        ),
        (
            {"passenger_count": 0},
            "DQ010", "WARNING"
        ),
        (
            {"passenger_count": 7},
            "DQ011", "WARNING"
        ),
        (
            {"fare_amount": -15.0},
            "DQ012", "WARNING"
        ),
        (
            {"total_amount": -20.0},
            "DQ013", "WARNING"
        ),
        (
            {"source_month": "2024-02"},
            "DQ014", "REJECTED"
        ),
        (
            {"trip_duration_minutes": 1441.0},
            "DQ015", "REJECTED"
        ),
        (
            {"rate_code_id": None},
            "DQ017", "WARNING"
        ),
        (
            {"payment_type": 99},
            "DQ018", "WARNING"
        ),
        (
            {"trip_distance": None},
            "DQ020", "REJECTED"
        ),
        (
            {"trip_distance": float("nan")},
            "DQ021", "REJECTED"
        )
    ]
)
def test_individual_quality_rules(
    spark, overrides, rule_id, expected_status
):

    row = evaluate(spark, overrides)

    assert rule_id in row.quality_flags

    assert row.quality_status == expected_status

    if expected_status == "REJECTED":
        assert rule_id in row.rejection_reasons
    else:
        assert rule_id in row.warning_reasons


@pytest.mark.parametrize(
    "distance, expected_status",
    [
        (50.0, "VALID"),
        (50.01, "WARNING"),
        (200.0, "WARNING"),
        (200.01, "REJECTED")
    ]
)
def test_distance_boundaries(
    spark, distance, expected_status
):

    row = evaluate(
        spark,
        {"trip_distance": distance}
    )

    assert row.quality_status == expected_status


@pytest.mark.parametrize(
    "duration, expected_status",
    [
        (0.0, "WARNING"),
        (0.01, "VALID"),
        (1440.0, "VALID"),
        (1440.01, "REJECTED")
    ]
)
def test_duration_boundaries(
    spark, duration, expected_status
):

    row = evaluate(
        spark,
        {"trip_duration_minutes": duration}
    )

    assert row.quality_status == expected_status


def test_rejection_overrides_warning(spark):

    row = evaluate(
        spark,
        {
            "trip_distance": 250.0,
            "passenger_count": None,
            "fare_amount": -10.0
        }
    )

    assert row.quality_status == "REJECTED"

    assert "DQ007" in row.rejection_reasons

    assert "DQ009" in row.warning_reasons
    assert "DQ012" in row.warning_reasons

    assert row.quality_flag_count == 3


def test_multiple_warning_flags(spark):

    row = evaluate(
        spark,
        {
            "passenger_count": None,
            "rate_code_id": None,
            "trip_distance": 0.0
        }
    )

    assert row.quality_status == "WARNING"

    assert set(row.quality_flags) == {
        "DQ006", "DQ009", "DQ017"
    }

    assert row.quality_flag_count == 3
    assert row.rejection_reasons == []


def test_infinite_distance(spark):

    row = evaluate(
        spark,
        {"trip_distance": float("inf")}
    )

    assert row.quality_status == "REJECTED"
    assert "DQ021" in row.rejection_reasons


def test_payment_type_zero_is_preserved(spark):

    row = evaluate(
        spark,
        {"payment_type": 0}
    )

    assert "DQ018" not in row.quality_flags
