"""
Shared Pytest fixtures for UrbanPulse.
"""

import pytest

from src.processing.spark_session import (
    create_spark_session
)


@pytest.fixture(scope="session")
def spark():

    session = create_spark_session(
        "UrbanPulse-Automated-Tests"
    )

    try:
        yield session

    finally:
        session.stop()
