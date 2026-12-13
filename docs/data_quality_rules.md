# UrbanPulse | Data Quality Framework

## 1. Overview

UrbanPulse implements 19 data quality rules to classify
urban mobility records before analytical processing.

The framework preserves raw source data, identifies
potential anomalies and separates rejected records
from accepted analytical records.

## 2. Classification Strategy

| Status | Description | Destination |
|---|---|---|
| VALID | No implemented quality rules triggered | Silver |
| WARNING | Non-critical quality issues detected | Silver |
| REJECTED | At least one rejection rule triggered | Quarantine |

Rejection rules take precedence over warning rules.

A record may trigger multiple quality rules.

## 3. Implemented Data Quality Rules

| Rule ID | Validation condition | Severity |
|---|---|---|
| DQ001 | Missing pickup timestamp | REJECTED |
| DQ002 | Missing dropoff timestamp | REJECTED |
| DQ003 | Negative trip duration | REJECTED |
| DQ004 | Zero trip duration | WARNING |
| DQ005 | Negative trip distance | REJECTED |
| DQ006 | Zero trip distance | WARNING |
| DQ007 | Trip distance greater than 200 miles | REJECTED |
| DQ008 | Trip distance greater than 50 and up to 200 miles | WARNING |
| DQ009 | Missing passenger count | WARNING |
| DQ010 | Zero passenger count | WARNING |
| DQ011 | Passenger count greater than six | WARNING |
| DQ012 | Negative fare amount | WARNING |
| DQ013 | Negative total amount | WARNING |
| DQ014 | Pickup timestamp outside source month | REJECTED |
| DQ015 | Trip duration greater than 24 hours | REJECTED |
| DQ017 | Missing rate code | WARNING |
| DQ018 | Unrecognized payment code | WARNING |
| DQ020 | Missing trip distance | REJECTED |
| DQ021 | Non-finite trip distance | REJECTED |

Thresholds are project-defined analytical policies,
not official NYC TLC validation requirements.

## 4. Validation Design Decisions

### Negative Financial Amounts

Negative financial amounts are retained with warnings
because they may represent corrections, adjustments
or disputed transactions.

Their exact business meaning cannot be established
from the available fields alone.

### Missing Passenger Information

Missing passenger counts are preserved rather than
automatically imputed.

This avoids introducing unsupported assumptions.

### Zero Distance and Duration

Zero-distance and zero-duration records are flagged.

Derived metrics use safe division to avoid invalid
speed and fare-per-mile calculations.

### Extreme Distance Values

Trips exceeding 200 miles are quarantined under
the project's conservative analytical policy.

This threshold may also capture legitimate unusual
journeys requiring manual review.

### Source Month Consistency

Records with pickup timestamps outside their source
month are quarantined for reconciliation.

They are not permanently deleted.

## 5. Verified Six-Month Results

| Classification | Records |
|---|---:|
| Raw records | 20,332,093 |
| Valid records | 17,666,110 |
| Warning records | 2,664,883 |
| Accepted records | 20,330,993 |
| Quarantined records | 1,100 |
| Unaccounted records | 0 |

Acceptance rate: 99.9946%.

Rejection rate: 0.0054%.

## 6. Quarantine Reason Distribution

| Rule | Reason | Records |
|---|---|---:|
| DQ003 | Negative trip duration | 300 |
| DQ007 | Extreme trip distance | 539 |
| DQ014 | Pickup outside source month | 149 |
| DQ015 | Excessive trip duration | 112 |
| Total | | 1,100 |

These counts represent the observed rejection reasons
for the January-June 2024 dataset.

In general, rule-level counts may overlap when
multiple rejection rules affect the same record.

## 7. Record Reconciliation

The pipeline validates the following relationships:

Raw records = Accepted records + Quarantined records

Accepted records = Valid records + Warning records

Accepted records = Analytical fact records

All six monthly partitions passed reconciliation.

## 8. Referential Integrity

Taxi zone reference validation checks:

- Unique location identifiers.
- Non-null location keys.
- Expected reference key range.
- Pickup location relationships.
- Dropoff location relationships.

The expanded analytical warehouse reported zero
unmatched pickup and dropoff location identifiers.

## 9. Automated Testing

The regression suite contains 32 data quality tests.

Tests cover:

- Individual validation rules.
- Distance and duration boundaries.
- Multiple simultaneous warning flags.
- Rejection precedence.
- Non-finite distance values.
- Preservation of payment code zero.

All 32 data quality tests passed in the final
regression execution.

## 10. Deferred Rules and Limitations

DQ016: Exact duplicate handling remains deferred.

DQ019: Taxi zone validation is performed at the
warehouse relationship level rather than as an
individual PySpark rejection rule.

Payment code descriptions require verification
against the applicable source documentation.

The acceptance rate measures compliance with the
implemented rules, not absolute data accuracy.

The pipeline preserves original source files and
quarantined records for future investigation.
