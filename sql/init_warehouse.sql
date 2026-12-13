-- UrbanPulse analytical warehouse initialization

CREATE SCHEMA IF NOT EXISTS staging;

CREATE SCHEMA IF NOT EXISTS core;

CREATE SCHEMA IF NOT EXISTS marts;

CREATE SCHEMA IF NOT EXISTS audit;


CREATE TABLE IF NOT EXISTS audit.pipeline_runs (

    run_id VARCHAR PRIMARY KEY,

    pipeline_name VARCHAR NOT NULL,

    source_month VARCHAR,

    started_at TIMESTAMPTZ NOT NULL,

    completed_at TIMESTAMPTZ,

    status VARCHAR NOT NULL
        CHECK (
            status IN (
                'RUNNING',
                'SUCCESS',
                'FAILED'
            )
        ),

    input_records BIGINT,

    output_records BIGINT,

    rejected_records BIGINT,

    execution_seconds DOUBLE,

    error_message VARCHAR

);
