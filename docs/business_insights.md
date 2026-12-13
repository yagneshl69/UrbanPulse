# UrbanPulse | Business Intelligence Report

## 1. Executive Summary

UrbanPulse analyzes 20,332,093 NYC yellow taxi records
from January to June 2024 to identify mobility demand,
geographic performance, financial trends and operational
data quality issues.

The analytical pipeline accepted 20,330,993 records and
quarantined 1,100 records, achieving a 99.9946% acceptance
rate with zero unaccounted records.

Accepted records represent $557.78 million in net
recorded transaction amounts.

## 2. Business Objectives

- Identify high-demand locations and operating hours.
- Evaluate monthly and quarterly mobility performance.
- Analyze geographic differences in transaction values.
- Understand airport-related mobility patterns.
- Evaluate recorded payment behavior.
- Monitor data quality and analytical reliability.
- Support evidence-based fleet allocation decisions.

## 3. Key Performance Indicators

| KPI | Value |
|---|---:|
| Raw records | 20,332,093 |
| Accepted records | 20,330,993 |
| Valid records | 17,666,110 |
| Warning records | 2,664,883 |
| Quarantined records | 1,100 |
| Acceptance rate | 99.9946% |
| Unaccounted records | 0 |
| Reporting months | 6 |
| Active pickup location IDs | 262 |
| Positive recorded amount | $564,668,549.11 |
| Negative recorded amount | -$6,887,433.40 |
| Net recorded amount | $557,781,115.71 |
| Average transaction amount | $27.44 |
| Average trip distance | 3.36 miles |
| Average trip duration | 16.87 minutes |

## 4. Quarterly Performance

| Metric | Q1 2024 | Q2 2024 |
|---|---:|---:|
| Accepted records | 9,554,321 | 10,776,672 |
| Reporting days | 91 | 91 |
| Average daily trips | 104,992.54 | 118,424.97 |
| Net recorded amount | $256,672,135.96 | $301,108,979.75 |
| Average transaction | $26.86 | $27.94 |

Quarterly trip volume increased by 12.79%, while net
recorded transaction amounts increased by 17.31%.

Both quarters contain 91 reporting days, supporting
a direct comparison of recorded activity.

## 5. Monthly Demand Analysis

| Month | Accepted records | Net recorded amount |
|---|---:|---:|
| January | 2,964,503 | $79,447,594.49 |
| February | 3,007,448 | $80,070,179.30 |
| March | 3,582,370 | $97,154,362.17 |
| April | 3,514,063 | $96,610,817.04 |
| May | 3,723,625 | $105,652,864.30 |
| June | 3,538,984 | $98,845,298.41 |

May recorded the highest trip volume and net transaction
amount during the observed reporting period.

March recorded the highest month-over-month trip growth
at 19.12%.

## 6. Geographic Intelligence

| Borough | Trip records | Trip share | Average transaction |
|---|---:|---:|---:|
| Manhattan | 18,107,655 | 89.06% | $23.14 |
| Queens | 1,831,095 | 9.01% | $68.48 |
| Brooklyn | 253,464 | 1.25% | $31.96 |
| Bronx | 58,836 | 0.29% | $34.94 |

Manhattan represents the largest observed pickup market.
Queens exhibits a higher average transaction amount,
which warrants further investigation into trip distance,
airport activity and service costs.

### Highest-volume pickup locations

1. Midtown Center: 954,867 records
2. Upper East Side South: 947,072 records
3. JFK Airport: 916,732 records
4. Upper East Side North: 879,889 records
5. Midtown East: 701,950 records

## 7. Operational Demand Intelligence

The busiest recorded pickup hour was 18:00,
with 1,456,714 accepted records.

The 17:00 and 19:00 hours also recorded substantial
pickup activity.

These observations support investigating increased
fleet availability during evening demand periods.

## 8. Airport Segment Analysis

| Segment | Trip records | Net recorded amount |
|---|---:|---:|
| Airport pickup | 1,475,098 | $109,595,134.77 |
| Airport dropoff | 432,281 | $35,853,379.88 |
| Airport to airport | 82,926 | $3,864,048.13 |
| Total | 1,990,305 | $149,312,562.78 |

Airport-related records account for approximately
9.79% of accepted records and 26.77% of net recorded
transaction amounts.

Higher transaction values do not necessarily imply
higher profitability because operating costs, waiting
times and empty return journeys are not available.

## 9. Data Quality Intelligence

| Month | Warning rate | Acceptance rate |
|---|---:|---:|
| January | 8.1246% | 99.9959% |
| February | 9.5708% | 99.9974% |
| March | 15.2507% | 99.9928% |
| April | 14.9783% | 99.9936% |
| May | 14.2601% | 99.9944% |
| June | 15.0430% | 99.9941% |

Warning rates increased substantially between January
and March.

Further investigation should examine rule-level warning
frequencies, missing passenger information, payment
categories and possible changes in source reporting.

## 10. Business Recommendations

| Finding | Recommended action | Success metric |
|---|---|---|
| Evening pickup concentration | Pilot additional evening fleet availability | Wait time and utilization |
| Manhattan pickup concentration | Evaluate targeted vehicle positioning | Trips per vehicle-hour |
| Higher Queens transaction values | Investigate airport and long-distance economics | Contribution per vehicle-hour |
| Quarterly demand growth | Review capacity planning assumptions | Service availability |
| Increased warning rates | Investigate source-level quality changes | Warning rate by rule |

These recommendations are analytical hypotheses.
Their effectiveness requires operational validation.

## 11. Assumptions and Limitations

- Analysis covers January through June 2024 only.
- The dataset represents NYC yellow taxi records, not
  the entire transportation market.
- Recorded transaction amounts are not company profit.
- Acceptance rate is not equivalent to data accuracy.
- Accepted records may contain non-critical warnings.
- Data quality thresholds are project-defined rules.
- Payment code interpretations require source validation.
- Annual seasonality cannot be established from six months.
- Fleet availability, operating costs and unmet demand
  are not directly measured.
- Observed relationships do not establish causation.
- No operational recommendations have been field-tested.

## 12. Data Source

NYC Taxi and Limousine Commission Trip Record Data:

https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

Reporting period: January-June 2024.

All reported metrics were derived from the UrbanPulse
analytical warehouse and verified pipeline outputs.
