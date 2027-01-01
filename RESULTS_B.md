# Project B: NYC 311 Data Quality Detection — Results

## 1. Dataset and Evaluation Design

Project B uses NYC 311 service-request data for data-quality profiling and corruption detection.

Two datasets are used for different purposes:

- **Official dataset:** 3,224,723 NYC 311 records created during calendar year 2023, used for real-data quality auditing.
- **Synthetic benchmark:** A 50,000-row sample used to inject controlled corruptions and evaluate detection methods. The corrupted benchmark contains 50,200 rows.

The synthetic benchmark contains 1,100 row-level corruption labels across 11 categories, with 100 examples per category. One additional schema-level issue renames `agency_name` to `agency_name_renamed`.

Therefore, the benchmark has 11 row-level categories and one separate schema-level issue.

## 2. Rule-Based Detection

The rule-based detector was evaluated against the 1,100 row-level ground-truth labels.

| Metric | Result |
|---|---:|
| True positives | 1,100 |
| False positives | 0 |
| False negatives | 0 |
| Precision | 1.0000 |
| Recall | 1.0000 |
| Macro F1-score | 1.0000 |

All 11 row-level categories achieved precision, recall and F1-score of 1.0000.

The schema-level rename was also detected separately.

**Interpretation:** The deterministic rules performed perfectly on this controlled synthetic benchmark. This does not establish perfect performance on unseen real-world corruption.

## 3. Isolation Forest

Isolation Forest was evaluated as an unsupervised anomaly-detection baseline.

| Metric | Result |
|---|---:|
| True positives | 118 |
| False positives | 1,211 |
| False negatives | 982 |
| Precision | 0.0888 |
| Recall | 0.1073 |
| F1-score | 0.0972 |

**Interpretation:** The current feature representation and Isolation Forest configuration showed limited detection performance on the injected corruption benchmark. It also generated a substantial number of false alarms.

## 4. Gemini LLM Detection

Two distinct evaluation scopes were recorded. Their metrics must not be combined.

### 4.1 Small controlled evaluation

| Metric | Result |
|---|---:|
| Sample size | 21 |
| Corrupted examples | 11 |
| Clean examples | 10 |
| True positives | 6 |
| False positives | 2 |
| False negatives | 5 |
| Precision | 0.7500 |
| Recall | 0.5455 |
| F1-score | 0.6316 |
| Latency | 7.44 seconds |
| API calls | 6 |
| API errors | 0 |

Token usage and API cost were not exposed by the current client.

### 4.2 Full benchmark binary evaluation

The detector comparison output records the following binary corruption-detection metrics:

| Metric | Result |
|---|---:|
| True positives | 7 |
| False positives | 0 |
| False negatives | 1,093 |
| Precision | 1.0000 |
| Recall | 0.0064 |
| F1-score | 0.0126 |

A predicted row can be counted as a binary detection even when its predicted corruption category is incorrect. Therefore, these metrics evaluate whether a row was flagged, not whether its corruption type was classified correctly.

**Interpretation:** The small controlled evaluation and full benchmark evaluation have different sample scopes and should be interpreted separately.

## 5. Hybrid Detection

The hybrid detector combines rule-based, ML and LLM flags using an OR-based strategy.

### 5.1 Overall binary detection metrics

| Metric | Result |
|---|---:|
| Total rows | 50,200 |
| Actual corrupted rows | 1,100 |
| Predicted corrupted rows | 2,311 |
| True positives | 1,100 |
| False positives | 1,211 |
| False negatives | 0 |
| Precision | 0.4760 |
| Recall | 1.0000 |
| F1-score | 0.6450 |

### 5.2 Category-wise recall

| Corruption category | Actual rows | Detected | Recall |
|---|---:|---:|---:|
| closed_before_created | 100 | 100 | 1.0000 |
| column_type_change | 100 | 100 | 1.0000 |
| complaint_descriptor_mismatch | 100 | 100 | 1.0000 |
| complaint_type_null_spike | 100 | 100 | 1.0000 |
| date_format_switch | 100 | 100 | 1.0000 |
| exact_duplicates | 100 | 100 | 1.0000 |
| latitude_longitude_swapped | 100 | 100 | 1.0000 |
| near_duplicates | 100 | 100 | 1.0000 |
| pii_in_free_text | 100 | 100 | 1.0000 |
| resolution_status_contradiction | 100 | 100 | 1.0000 |
| zip_borough_mismatch | 100 | 100 | 1.0000 |

All 11 categories achieved 100% recall on the synthetic benchmark.

**Interpretation:** The hybrid pipeline detected all injected corruptions but produced 1,211 false positives. All hybrid false positives in this evaluation came from the ML detector. High recall therefore came at the cost of lower precision.

## 6. Detector Comparison

The following table compares binary corruption detection on the 50,200-row benchmark.

| Method | Precision | Recall | F1-score |
|---|---:|---:|---:|
| Rule-Based | 1.0000 | 1.0000 | 1.0000 |
| Isolation Forest | 0.0888 | 0.1073 | 0.0972 |
| Gemini LLM | 1.0000 | 0.0064 | 0.0126 |
| Hybrid | 0.4760 | 1.0000 | 0.6450 |

The Gemini LLM's separate 21-row controlled evaluation achieved F1 = 0.6316 and is reported independently in Section 4.

## 7. Official 2023 Dataset Quality Audit

The official NYC 311 dataset was audited separately from the synthetic benchmark.

### 7.1 Dataset integrity

| Check | Result |
|---|---:|
| Total records | 3,224,723 |
| Unique `unique_key` values | 3,224,723 |
| Duplicate unique keys | 0 |
| Exact duplicate rows detected within chunks | 0 |
| Invalid created dates | 0 |
| Invalid closed dates | 0 |
| Closed-before-created records | 4,313 (0.1337%) |
| Latitude outside checked NYC range | 0 |
| Longitude outside checked NYC range | 0 |

The 4,313 date-order anomalies require further investigation. The audit identifies the condition but does not establish its cause.

### 7.2 ZIP-code validation

ZIP codes were rechecked using pandas string dtype to preserve leading zeros and avoid numeric conversion.

| Check | Count | Percentage |
|---|---:|---:|
| Valid five-digit ZIP values | 3,186,200 | 98.804% |
| Missing values | 38,522 | 1.195% |
| Other formats | 1 | 0.00003% |
| Total | 3,224,723 | 100% |

The single other-format value was `na`.

The initial audit report's 95.7367% invalid ZIP figure resulted from incorrect dtype handling and should not be interpreted as the actual invalid ZIP rate.

### 7.3 Missing-value observations

Missingness varied by field. Some fields had high missing percentages, including:

- `descriptor_2`: 60.61%
- `landmark`: 39.78%
- `facility_type`: 99.48%
- `due_date`: 99.61%
- `vehicle_type`: 99.44%
- `taxi_company_borough`: 99.94%
- `taxi_pick_up_location`: 98.91%

These fields may be applicable only to particular service-request categories. Missing values alone do not prove corruption.

Four computed-region fields were entirely missing in the audited extract. Their cause was not established.

### 7.4 Borough distribution

| Borough | Records |
|---|---:|
| Brooklyn | 1,000,859 |
| Queens | 776,644 |
| Bronx | 627,784 |
| Manhattan | 685,350 |
| Staten Island | 128,092 |
| Unspecified | 5,994 |

## 8. Cost, Throughput and Scale

### 8.1 Measured rule detector performance

The rule-based detector was executed on the 50,200-row corrupted dataset using the local Python environment.

| Metric | Result |
|---|---:|
| Rows processed | 50,200 |
| End-to-end runtime | 1.7598 seconds |
| Approximate throughput | 28,525.68 rows/second |
| Macro F1-score | 1.0000 |

Runtime was measured using Python's `time.perf_counter()` around the complete rule detector execution.

**Measurement note:** End-to-end runtime includes CSV loading, detection, metric calculation and report writing. Throughput is calculated as total rows divided by end-to-end runtime. This is a single local run, not a repeated benchmark or production performance guarantee.

### 8.2 Cost and remaining measurements

The following measurements remain incomplete:

- LLM cost per million rows.
- False-alarm rate on independently generated clean batches.
- Repeated-run performance variability.
- Production-scale throughput and load testing.

Gemini token usage and API cost were not exposed by the current client, so no cost estimate is claimed.

### 8.3 Proposed scale architecture

For a system processing 50 million rows per day across 120 customers:

1. Stream or batch ingestion with customer-specific schema validation.
2. Deterministic schema and row-level rules on every record.
3. Batch statistics for distribution shifts and null spikes.
4. ML anomaly scoring as a secondary signal.
5. LLM review only for selected flagged examples or sampled batches.
6. Per-customer monitoring, audit logs and versioned rules.

This architecture is a design proposal, not a load-tested result.

## 9. Limitations

- The synthetic benchmark uses controlled injected corruptions and may not represent the full diversity of real-world data-quality problems.
- Rule-based performance is measured against the defined synthetic ground truth.
- Isolation Forest performance is limited on the current feature set and configuration.
- LLM evaluation scopes differ and should not be compared as if they used the same sample.
- Hybrid detection has high recall but also a substantial false-positive count.
- Some official dataset missing values may be structurally expected or conditional.
- The official audit's exact-duplicate check is performed within chunks; global duplicate-key checking is separately performed using `unique_key`.
- API cost, repeated-run variability and production-scale load testing remain incomplete.

## 10. Conclusion

On the controlled synthetic benchmark, the rule-based detector achieved the strongest measured balance of precision and recall. The hybrid detector achieved complete recall across the 11 injected row-level categories but produced more false positives. Isolation Forest and the full-benchmark Gemini binary evaluation showed limited recall.

The separate official 2023 audit covered 3,224,723 records and found no duplicate unique keys or invalid date parses, while identifying 4,313 date-order anomalies for further investigation.

Results should be interpreted within their respective evaluation scopes. Synthetic benchmark performance does not establish equivalent performance on unseen production data.