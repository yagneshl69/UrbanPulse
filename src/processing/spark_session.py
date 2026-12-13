"""
UrbanPulse - Centralized Spark Session Configuration.
"""

import os

from pyspark.sql import SparkSession


def create_spark_session(app_name="UrbanPulse"):
    """Create a reusable Spark session."""

    spark = (
        SparkSession.builder
        .appName(app_name)
        .master(os.getenv("SPARK_MASTER", "local[2]"))
        .config(
            "spark.driver.memory",
            os.getenv("SPARK_DRIVER_MEMORY", "2g")
        )
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.sql.session.timeZone", "America/New_York")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("ERROR")

    return spark
