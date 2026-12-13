"""
UrbanPulse - Data Quality Validation Engine.

Classifies transportation records as VALID,
WARNING or REJECTED while preserving rule violations.
"""

from pyspark.sql import functions as F


def apply_quality_rules(df):
    """Evaluate row-level data quality rules."""

    pickup = F.col("pickup_datetime")
    dropoff = F.col("dropoff_datetime")
    distance = F.col("trip_distance")
    duration = F.col("trip_duration_minutes")
    passengers = F.col("passenger_count")
    payment = F.col("payment_type")

    rules = [
        ("DQ001", "REJECT",
         pickup.isNull()),

        ("DQ002", "REJECT",
         dropoff.isNull()),

        ("DQ003", "REJECT",
         duration < 0),

        ("DQ004", "WARNING",
         duration == 0),

        ("DQ005", "REJECT",
         distance < 0),

        ("DQ006", "WARNING",
         distance == 0),

        ("DQ007", "REJECT",
         distance > 200),

        ("DQ008", "WARNING",
         (distance > 50) & (distance <= 200)),

        ("DQ009", "WARNING",
         passengers.isNull()),

        ("DQ010", "WARNING",
         passengers == 0),

        ("DQ011", "WARNING",
         passengers > 6),

        ("DQ012", "WARNING",
         F.col("fare_amount") < 0),

        ("DQ013", "WARNING",
         F.col("total_amount") < 0),

        ("DQ014", "REJECT",
         pickup.isNotNull() &
         (
             F.date_format(pickup, "yyyy-MM")
             != F.col("source_month")
         )),

        ("DQ015", "REJECT",
         duration > 1440),

        ("DQ017", "WARNING",
         F.col("rate_code_id").isNull()),

        ("DQ018", "WARNING",
         payment.isNull() |
         (~payment.isin(0, 1, 2, 3, 4, 5, 6))),

        ("DQ020", "REJECT",
         distance.isNull()),

        ("DQ021", "REJECT",
         F.isnan(distance) |
         (F.abs(distance) == float("inf")))
    ]

    all_flags = []
    reject_flags = []
    warning_flags = []

    for rule_id, severity, condition in rules:

        flag = F.when(
            F.coalesce(condition, F.lit(False)),
            F.lit(rule_id)
        )

        all_flags.append(flag)

        if severity == "REJECT":
            reject_flags.append(flag)
        else:
            warning_flags.append(flag)

    df = (
        df
        .withColumn(
            "quality_flags",
            F.array_compact(F.array(*all_flags))
        )
        .withColumn(
            "rejection_reasons",
            F.array_compact(F.array(*reject_flags))
        )
        .withColumn(
            "warning_reasons",
            F.array_compact(F.array(*warning_flags))
        )
        .withColumn(
            "quality_status",
            F.when(
                F.size("rejection_reasons") > 0,
                F.lit("REJECTED")
            )
            .when(
                F.size("warning_reasons") > 0,
                F.lit("WARNING")
            )
            .otherwise(F.lit("VALID"))
        )
        .withColumn(
            "quality_flag_count",
            F.size("quality_flags")
        )
    )

    return df
