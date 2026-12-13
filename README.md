# UrbanPulse

### End-to-End Data Engineering & Business Intelligence Platform

UrbanPulse is an end-to-end data engineering and business intelligence
platform that transforms millions of real-world urban mobility records
into actionable insights through automated PySpark pipelines and robust
data quality validation.

It integrates a dimensional DuckDB warehouse, advanced SQL analytics
and dbt models to uncover mobility demand patterns, geographic trends
and financial performance.

An interactive Streamlit dashboard delivers dynamic reporting,
business intelligence and pipeline monitoring, supported by automated
testing and execution auditing.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PySpark](https://img.shields.io/badge/PySpark-4.0.1-E25A1C?logo=apachespark&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-1.3.2-FFF000?logo=duckdb&logoColor=black)
![dbt](https://img.shields.io/badge/dbt-Core-FF694B?logo=dbt&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-Analytics-336791)
![Tests](https://img.shields.io/badge/Pytest-50%20Passed-success)

---

## Project Overview

UrbanPulse processes NYC Taxi and Limousine Commission
yellow taxi trip records from January through June 2024.

The project demonstrates a reproducible analytical workflow
covering data ingestion, transformation, quality validation,
dimensional modelling, business intelligence and automated testing.

It was developed as an independent engineering portfolio project
to demonstrate practical data engineering, analytics engineering,
business analysis and software development skills.

## Verified Project Results

| Metric | Result |
|---|---:|
| Raw records processed | 20,332,093 |
| Accepted records | 20,330,993 |
| Valid records | 17,666,110 |
| Accepted with warnings | 2,664,883 |
| Quarantined records | 1,100 |
| Data acceptance rate | 99.9946% |
| Unaccounted records | 0 |
| Reporting period | January-June 2024 |
| Net recorded transaction amount | $557,781,115.71 |
| Active pickup location IDs | 262 |
| Data quality rules | 19 |
| Dimensional tables | 4 |
| Analytical marts | 8 |
| dbt models | 5 |
| Pytest regression tests passed | 50 |
| dbt data tests passed | 20 |
| Expanded dashboard scenarios passed | 10 |
| Warehouse refresh runtime | 81.45 seconds |

The acceptance rate measures compliance with project-defined
validation rules, not overall data accuracy.

The reported runtime measures the warehouse-only refresh,
not the complete raw-to-dashboard ETL process.

## System Architecture

```mermaid
flowchart TD
    A[NYC TLC Public Data] --> B[Python Ingestion]
    B --> C[Bronze Layer - Raw Parquet]
    C --> D[PySpark Transformation]
    D --> E[19 Data Quality Rules]
    E --> F[Silver Layer - Accepted Parquet]
    E --> G[Quarantine Layer]
    F --> H[DuckDB Staging Views]
    G --> H
    R[Taxi Zone Reference Data] --> H
    H --> I[Dimensional Data Warehouse]
    I --> J[Eight Business Analytics Marts]
    I --> K[dbt Analytics Models]
    J --> L[Streamlit and Plotly Dashboard]
    K --> L
    M[Python Pipeline Orchestrator] -.-> B
    M -.-> D
    M -.-> H
    M -.-> K
    M --> N[Pipeline Execution Audit]
    N --> L
    O[Pytest and GitHub Actions] -.-> D
    P[dbt Data Tests] -.-> K
```

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming | Python 3.12 |
| Data ingestion | Requests, PyArrow |
| Data processing | Apache PySpark |
| Data storage | Apache Parquet |
| Analytical warehouse | DuckDB |
| Data modelling | SQL, Star Schema |
| Analytics engineering | dbt Core, dbt-duckdb |
| Orchestration | Python |
| Business intelligence | Streamlit, Plotly |
| Testing | Pytest, dbt, Streamlit AppTest |
| Continuous integration | GitHub Actions |
| Version control | Git, GitHub |
| Development environment | Google Cloud Shell, Linux |

## Data Engineering Pipeline

### Bronze Layer

- Automated monthly dataset ingestion.
- HTTP retry configuration.
- Parquet metadata validation.
- SHA-256 checksum calculation.
- Reuse of existing readable datasets.
- Preservation of original source files.

### Silver Layer

- PySpark-based column normalization.
- Temporal feature engineering.
- Trip duration and speed calculations.
- Fare-per-mile and tip percentage calculations.
- Safe handling of division by zero.
- Nineteen data quality validation rules.
- Monthly partitioned Parquet storage.
- Separate quarantine storage for rejected records.

### Gold Layer

- DuckDB analytical warehouse.
- Dimensional data modelling.
- Business-focused SQL transformations.
- Eight analytical marts.
- Five dbt models and twenty data tests.
- Financial and record-level count reconciliation.

## Dimensional Data Model

The fact view represents one accepted source record.
Pickup and dropoff locations share a role-playing
location dimension.

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_TRIPS : date_key
    DIM_TIME ||--o{ FACT_TRIPS : hour_key
    DIM_PAYMENT ||--o{ FACT_TRIPS : payment_type
    DIM_LOCATION ||--o{ FACT_TRIPS : pickup_location_id
    DIM_LOCATION ||--o{ FACT_TRIPS : dropoff_location_id

    DIM_DATE {
        int date_key PK
        date full_date
        int year
        int month
    }

    DIM_TIME {
        int hour_key PK
        string time_period
        boolean is_peak_hour
    }

    DIM_LOCATION {
        int location_id PK
        string borough
        string zone_name
        string location_category
    }

    DIM_PAYMENT {
        int payment_type PK
        string payment_description
        string payment_category
    }

    FACT_TRIPS {
        int date_key FK
        int hour_key FK
        int payment_type FK
        int pickup_location_id FK
        int dropoff_location_id FK
        double trip_distance
        double trip_duration_minutes
        double total_amount
        string quality_status
    }
```

The source data does not provide a guaranteed unique trip
identifier. The fact view therefore does not claim a
unique trip-level primary key.

## Business Analytics Marts

| Mart | Business purpose |
|---|---|
| executive_kpis | Overall business performance |
| monthly_performance | Monthly growth and transaction trends |
| daily_trends | Daily mobility demand |
| hourly_demand | Peak-hour and operating patterns |
| zone_performance | Geographic demand analysis |
| payment_analysis | Recorded payment distribution |
| airport_analytics | Airport-related trip segments |
| data_quality | Validation and reconciliation monitoring |

## Interactive Dashboard

UrbanPulse includes five analytical sections:

1. Executive Overview
2. Demand Intelligence
3. Geographic Analytics
4. Financial Analytics
5. Data Quality and Operations

The dashboard supports month selection, interactive
visualizations, KPI reporting and CSV exports.

### Dashboard Screenshots

Actual dashboard outputs generated from the January-June 2024
analytical warehouse.

#### Executive Overview

![Executive Overview](docs/screenshots/01_executive_overview.png)

#### Demand Intelligence

![Demand Intelligence](docs/screenshots/02_demand_intelligence.png)

#### Geographic Analytics

![Geographic Analytics](docs/screenshots/03_geographic_analytics.png)

#### Financial Analytics

![Financial Analytics](docs/screenshots/04_financial_analytics.png)

#### Data Quality & Operations

![Data Quality & Operations](docs/screenshots/05_data_quality_operations.png)

### Live Demo

**[Launch UrbanPulse Live Dashboard](https://urbanpulse-69.streamlit.app)**

The public dashboard is deployed on Streamlit Community Cloud
and is accessible without authentication.

Explore five interactive analytical sections:

- Executive Overview
- Demand Intelligence
- Geographic Analytics
- Financial Analytics
- Data Quality & Operations

The deployment uses a portable 4.26 MiB DuckDB analytical
snapshot representing 20,332,093 processed NYC taxi records
from January to June 2024.

Features include interactive reporting filters, geographic
rankings, financial analysis and downloadable CSV reports.

The public application serves historical analytical results.
It does not execute live ETL or accept arbitrary dataset uploads.

For deployment details, see the
[Public Demo Documentation](public_demo/README.md).

## Business Intelligence Findings

- Q2 recorded 12.79% more accepted trip records than Q1.
- Quarterly net recorded amounts increased by 17.31%.
- May recorded the highest monthly trip volume.
- Manhattan accounted for 89.06% of accepted pickup records.
- Queens recorded an average transaction amount of $68.48.
- The busiest recorded pickup hour was 18:00.
- Airport-related records represented approximately 26.77%
  of net recorded transaction amounts.
- Warning rates increased substantially between January
  and March, warranting further investigation.

Read the complete
[Business Intelligence Report](docs/business_insights.md)
for findings, recommendations and analytical limitations.

## Project Documentation

| Document | Description |
|---|---|
| [Business Intelligence Report](docs/business_insights.md) | Business findings, KPIs and recommendations |
| [Data Quality Framework](docs/data_quality_rules.md) | Validation rules, design decisions and reconciliation |

## Repository Structure

```text
UrbanPulse/
|-- .github/workflows/
|   `-- ci.yml
|-- analytics/
|   |-- config/
|   |-- models/
|   `-- tests/
|-- dashboards/
|   `-- app.py
|-- docs/
|   `-- business_insights.md
|-- sql/
|   |-- core/
|   |-- marts/
|   |-- staging/
|   `-- init_warehouse.sql
|-- src/
|   |-- ingestion/
|   |-- processing/
|   |-- quality/
|   |-- warehouse/
|   `-- run_pipeline.py
|-- tests/
|-- .gitignore
|-- pytest.ini
|-- requirements.txt
`-- README.md
```

Raw datasets, generated Parquet partitions, warehouse
database files, virtual environments and execution logs
are excluded from version control.

## Getting Started

### Prerequisites

- Python 3.12
- Java 21
- Git
- Linux or a compatible development environment
- Sufficient memory and storage for the selected datasets
- Internet access for public dataset downloads

The full six-month run was verified in Google Cloud Shell
with 4 CPU cores and approximately 15 GiB of RAM.

### 1. Install Dependencies

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

### 2. Run Automated Tests

```bash
python -m pytest tests/ -v
```

### 3. Execute the Complete Pipeline

For a smaller initial run:

```bash
python -m src.run_pipeline \
    --year 2024 \
    --months 1
```

For the complete six-month dataset:

```bash
python -m src.run_pipeline \
    --year 2024 \
    --months 1 2 3 4 5 6
```

The pipeline downloads public datasets, transforms source
records, validates the outputs, builds the warehouse and
executes dbt models and data tests.

Warehouse construction includes all available processed
partitions in the local project directories.

### 4. Refresh the Warehouse

After processing the required datasets:

```bash
python -m src.run_pipeline \
    --year 2024 \
    --months 1 2 3 4 5 6 \
    --warehouse-only
```

### 5. Launch the Dashboard

```bash
python -m streamlit run dashboards/app.py
```

Open the local Streamlit URL displayed in the terminal.

Google Cloud Shell web preview may require additional
browser address and proxy configuration.

## Testing and Reliability

### Pytest Regression Tests

| Test category | Passed |
|---|---:|
| Data ingestion | 9 |
| Data transformations | 9 |
| Data quality validation | 32 |
| Total | 50 |

### Integration Validation

- Twenty dbt data tests passed.
- Ten expanded dashboard scenarios passed.
- Six monthly record reconciliations passed.
- Financial reconciliation passed.
- Fact-dimension relationship checks passed.
- Zero unmatched pickup and dropoff location IDs.
- Zero unaccounted source records.

### Continuous Integration

The GitHub Actions workflow is configured to install
dependencies, validate Python syntax, execute regression
tests and upload JUnit XML test reports.

Full-dataset warehouse and dashboard integration tests
are executed separately from the lightweight CI workflow.

## Data Source

NYC Taxi and Limousine Commission:

https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

Dataset: Yellow Taxi Trip Records.

Reporting period: January-June 2024.

Taxi zone reference data is obtained from the TLC
public reference dataset.

Source data remains attributable to its original provider.

## Project Limitations

- PySpark currently runs in local execution mode.
- The warehouse uses embedded DuckDB rather than
  a managed cloud data warehouse.
- The development environment is Google Cloud Shell,
  not a persistent production deployment.
- Data quality thresholds are project-defined.
- Acceptance rate does not establish data accuracy.
- Accepted records may contain non-critical warnings.
- Exact duplicate removal is not implemented.
- Payment code descriptions require source verification.
- Recorded transaction amounts do not represent profit.
- Six months of data cannot establish annual seasonality.
- Monthly partition replacement is not transactional.
- The pipeline is manually triggered rather than scheduled.
- Business recommendations have not been field-tested.

## Author

**Yagnesh L**

Computer Science and Business Systems
BMS College of Engineering, Bengaluru

Independent portfolio project focused on data engineering,
analytics engineering and business intelligence.

Developed with AI-assisted implementation guidance,
hands-on execution, testing and iterative verification.
