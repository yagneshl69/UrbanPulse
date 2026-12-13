# UrbanPulse

### Cloud-Native Data Engineering and Urban Mobility Intelligence Platform

## Overview

UrbanPulse is an independent end-to-end data engineering
project designed to ingest, process, validate and analyze
large-scale urban transportation datasets.

The platform aims to transform raw transportation records
into reliable analytical datasets through automated data
pipelines, distributed processing and cloud data warehousing.

## Problem Statement

Urban transportation systems generate large volumes of data.
Processing this data efficiently, maintaining data quality
and extracting actionable insights require scalable and
reliable data infrastructure.

UrbanPulse addresses this problem through a modular,
cloud-native data engineering architecture.

## Project Objectives

- Automate real-world transportation data ingestion.
- Implement Bronze, Silver and Gold data layers.
- Process large datasets using Apache Spark.
- Implement automated data quality validation.
- Support incremental and idempotent data processing.
- Build an analytical warehouse using Google BigQuery.
- Orchestrate workflows using Apache Airflow.
- Benchmark processing performance and query efficiency.
- Develop interactive mobility intelligence dashboards.
- Deploy a reproducible data pipeline on Google Cloud.

## Proposed Architecture

NYC TLC Public Dataset
        |
Python Data Ingestion
        |
Bronze Layer - Google Cloud Storage
        |
PySpark Transformation and Validation
        |
Silver Layer - Google Cloud Storage
        |
Gold Layer - BigQuery and dbt
        |
Looker Studio Analytics Dashboard

Apache Airflow will orchestrate the pipeline.

## Planned Technology Stack

| Category | Technology |
|---|---|
| Programming | Python |
| Data Analysis | Pandas, NumPy |
| Distributed Processing | Apache Spark, PySpark |
| Workflow Orchestration | Apache Airflow |
| Cloud Platform | Google Cloud Platform |
| Data Lake | Google Cloud Storage |
| Data Warehouse | Google BigQuery |
| Data Transformation | SQL, dbt |
| Storage Format | Apache Parquet |
| Visualization | Looker Studio |
| Testing | Pytest |
| Containerization | Docker |
| CI/CD | GitHub Actions |
| Version Control | Git, GitHub |

## Data Source

New York City Taxi and Limousine Commission (NYC TLC)
Trip Record Data.

Official source:
https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

## Development Roadmap

- [x] Environment verification
- [x] Project initialization
- [x] Modular directory structure
- [x] Dependency management
- [x] Git security configuration
- [ ] Automated data ingestion
- [ ] Exploratory data analysis
- [ ] PySpark transformations
- [ ] Data quality framework
- [ ] Google Cloud Storage integration
- [ ] BigQuery data warehouse
- [ ] Apache Airflow orchestration
- [ ] dbt data modeling
- [ ] Performance benchmarking
- [ ] Interactive analytics dashboard
- [ ] Cloud deployment
- [ ] Final documentation and release

## Project Status

Under active development.

## Author

Yagnesh L

Computer Science and Business Systems
BMS College of Engineering

## Implemented Engineering Milestones

- Automated monthly NYC TLC data ingestion.
- SHA-256 checksum generation and Parquet metadata validation.
- Existing-file detection for repeatable ingestion.
- Exploratory data profiling using Pandas.
- PySpark-based schema normalization and feature engineering.
- 19 row-level data quality validation rules.
- Monthly partitioned Silver and Quarantine datasets.
- Record-count reconciliation and pipeline integrity auditing.
- Repeatable monthly transformations.
- 50 automated tests using Pytest.

## Verified Pipeline Results

Dataset: NYC Yellow Taxi Trip Records, January-February 2024.

| Metric | Result |
|---|---:|
| Total raw records | 5,972,150 |
| Valid records | 5,443,245 |
| Warning records | 528,706 |
| Silver records | 5,971,951 |
| Quarantined records | 199 |
| Unaccounted records | 0 |
| Acceptance rate | 99.9967% |
| Implemented quality rules | 19 |
| Automated tests passed | 50/50 |

### Transformation Performance

| Dataset | Records | Execution Time |
|---|---:|---:|
| January 2024 | 2,964,624 | 70.02 seconds |
| February 2024 | 3,007,526 | 73.25 seconds |

These measurements were obtained using PySpark 4.0.1
in Google Cloud Shell with local[2] execution mode
and a 2 GB Spark driver memory configuration.

Results are environment-specific and do not represent
distributed cluster performance.

## Local Execution

### Install dependencies

Requires Python 3.12 and Java 21 for the verified setup.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Download monthly datasets

```bash
python -m src.ingestion.download_tlc --year 2024 --month 1
python -m src.ingestion.download_tlc --year 2024 --month 2
```

### Execute transformations

```bash
python -m src.processing.transform_trips --year 2024 --month 1
python -m src.processing.transform_trips --year 2024 --month 2
```

### Audit pipeline integrity

```bash
python -m src.quality.audit_pipeline
```

### Execute automated tests

```bash
python -m pytest -v
```

## Data Quality Strategy

Records are classified into three categories:

- VALID: No implemented validation rules violated.
- WARNING: Potential anomalies requiring analytical caution.
- REJECTED: Records violating project-defined rejection rules.

Valid and warning records are retained in the Silver layer.
Rejected records are preserved in the Quarantine layer
with explicit rejection reasons.

Acceptance does not imply that every record is suitable
for every business metric.

## Current Limitations

- Spark currently executes in single-machine local mode.
- Duplicate reconciliation remains pending.
- Official taxi zone reference validation remains pending.
- Monthly overwrite is not transactional publication.
- Automated tests do not represent complete code coverage.
- Cloud storage, warehouse, orchestration and business
  intelligence integrations are upcoming milestones.

UrbanPulse is an independently developed educational
data engineering and business intelligence project.
