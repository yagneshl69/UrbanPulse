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
