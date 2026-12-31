
# Project B: NYC 311 Data Quality Detection

## 1. Dataset Overview

- Dataset: NYC 311 Service Requests (2023)
- Original sample size: 50,000 rows
- Number of columns: 44
- Corrupted dataset size: 50,100 rows
- Ground-truth corrupted records: 1,300
- Corruption categories: 12

The dataset was profiled to identify missing values, duplicate records, unique values and invalid data patterns.

## 2. Corruption Injection

Twelve types of data corruption were introduced:

1. Missing values
2. Invalid categories
3. Malformed dates
4. Future dates
5. Negative values
6. Latitude out of range
7. Longitude out of range
8. Invalid ZIP codes
9. Leading/trailing whitespace
10. Case inconsistency
11. Date logic errors
12. Duplicate records

A fixed random seed was used to make corruption injection reproducible.

## 3. Detection Methods and Results

### Rule-Based Detector

The rule-based detector checks predefined data-quality conditions.

Average F1-score across corruption categories: **0.9684**

Most corruption categories achieved precision, recall and F1-score of 1.0. Date logic errors produced false positives.

### Machine Learning Detector

Algorithm: Isolation Forest

| Metric | Result |
|---|---:|
| Precision | 0.0339 |
| Recall | 0.0331 |
| F1-score | 0.0335 |

Isolation Forest performed poorly on this heterogeneous synthetic corruption dataset. Anomaly detection did not reliably identify all injected corruption patterns.

### LLM-Based Detector

Model: Gemini

The detector evaluated a random sample of 30 rows.

| Metric | Result |
|---|---:|
| Sample size | 30 |
| Successful API calls | 29 |
| Failed API calls | 1 |
| Evaluated rows | 29 |
| Precision | 0.50 |
| Recall | 0.50 |
| F1-score | 0.50 |
| Latency | 174.29 seconds |

One response failed JSON parsing and was excluded from metric calculations. Failed requests were not treated as negative predictions.

These metrics represent only the successfully evaluated sample and should not be interpreted as full-dataset performance.

### Hybrid Detector

The hybrid detector combines rule-based, ML and available LLM predictions using an OR-based decision.

| Metric | Result |
|---|---:|
| Total rows | 50,100 |
| Actual corrupted rows | 1,300 |
| Predicted corrupted rows | 2,550 |
| True positives | 1,300 |
| False positives | 1,250 |
| False negatives | 0 |
| Precision | 0.5098 |
| Recall | 1.0000 |
| F1-score | 0.6753 |

The LLM evaluated only 30 sampled rows. Of these, 29 calls succeeded and one failed. The remaining 50,070 rows were not evaluated by the LLM.

The hybrid score is primarily influenced by rule-based and ML predictions. The high false-positive count is largely associated with combining anomaly flags using OR logic.

## 4. Comparison

| Method | F1-score |
|---|---:|
| Rule-based | 0.9684 (macro average) |
| Isolation Forest | 0.0335 |
| Gemini LLM | 0.50 (29 evaluated rows) |
| Hybrid | 0.6753 |

Note: These results use different evaluation scopes. The rule-based score is a macro average across corruption categories, the LLM score is based on a small sample, and the hybrid score is calculated across the full dataset. They should not be treated as a perfectly controlled comparison.

## 5. Limitations

- The experiment uses a 50,000-row sample, not the full NYC 311 dataset.
- The LLM experiment evaluated only 30 sampled rows.
- One LLM API response failed JSON parsing and was excluded from evaluation.
- LLM latency includes request delays and API processing time.
- Isolation Forest struggled with heterogeneous corruption patterns.
- The hybrid approach increased false positives.
- Production throughput and cost at 50 million rows per day have not been benchmarked.

## 6. Scaling Strategy

For a production environment supporting 120 customers and 50 million rows per day, the proposed architecture would include:

- Distributed processing using Apache Spark.
- Kafka for streaming data ingestion.
- Configurable validation rules for each customer.
- ML-based anomaly detection as a secondary signal.
- LLM-based analysis for selected suspicious records.
- Monitoring, logging and customer-specific reporting.
- Batch processing and scalable storage.

This is a proposed architecture and has not been load-tested in this experiment.

## 7. Conclusion

The rule-based detector performed best on the injected corruption categories in this experiment. Isolation Forest struggled with the diverse corruption patterns, while the LLM experiment was limited by API restrictions and sample size.

The hybrid detector achieved 100% recall but generated a high number of false positives.

A practical production system should use rule-based checks as its primary validation layer, with ML and LLM methods applied selectively to improve coverage and investigation.
