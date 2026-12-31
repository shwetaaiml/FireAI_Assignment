# \# Project B: NYC 311 Data Quality Detection

# 

# \## 1. Dataset and Raw Profile

# 

# \*\*Source:\*\* NYC Open Data – NYC 311 requests created during calendar year 2023.

# 

# \- Original sample: 50,000 rows and 44 columns.

# \- Corrupted batch: 50,200 rows.

# \- Random seed: 42.

# \- Row-level ground truth: 1,100 affected rows across 11 corruption categories.

# \- Schema-level ground truth: one renamed-column issue.

# 

# The raw profile is generated using:

# 

# ```bash

# python project\_b/data\_quality.py

# ```

# 

# It reports column types, missing values, duplicate counts, unique values and numeric summaries.

# 

# The original dataset already contains missing values and other quality irregularities. These are not automatically considered injected corruption.

# 

# \## 2. Corruption Injector

# 

# The injector covers all 12 requested corruption categories:

# 

# 1\. Renamed column (schema-level).

# 2\. Column type change.

# 3\. Date format switch partway through the batch.

# 4\. Latitude and longitude swapped.

# 5\. Exact duplicates.

# 6\. Near-duplicates.

# 7\. Null spike in one agency's records.

# 8\. Closed date earlier than created date.

# 9\. ZIP code inconsistent with borough.

# 10\. Complaint Type inconsistent with Descriptor.

# 11\. Resolution Description contradicting Status.

# 12\. Synthetic personal-data patterns in free text.

# 

# The PII test values are synthetic placeholders, not real personal data.

# 

# Schema-level detection is reported separately from row-level metrics.

# 

# \## 3. Rule-Based Detector Results

# 

# The rule-based detector was evaluated on the controlled injected batch.

# 

# | Corruption Type | TP | FP | FN | Precision | Recall | F1 |

# |---|---:|---:|---:|---:|---:|---:|

# | Column type change | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | Date format switch | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | Latitude/longitude swapped | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | Exact duplicates | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | Near-duplicates | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | Agency null spike | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | Closed before created | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | ZIP/borough mismatch | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | Complaint/descriptor mismatch | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | Resolution/status contradiction | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# | PII pattern in free text | 100 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

# 

# \*\*Macro F1: 1.0000\*\*

# 

# The schema check also detected the missing required `agency\_name` column caused by the rename.

# 

# The schema-level result is not included in the row-level macro F1.

# 

# \*\*Limitation:\*\* These results come from a controlled synthetic corruption set. Several rules directly target the injected patterns. They do not prove equivalent performance on naturally occurring or unseen corruption. False-alarm rates on independently generated clean batches have not yet been measured.

# 

# \## 4. Statistical/ML Detector

# 

# \*\*Algorithm:\*\* Isolation Forest

# 

# | Metric | Result |

# |---|---:|

# | Ground-truth rows | 1,100 |

# | Detected anomalies | 1,296 |

# | Precision | 0.0494 |

# | Recall | 0.0582 |

# | F1-score | 0.0534 |

# 

# The generic Isolation Forest feature set performs poorly on the heterogeneous injected corruption categories.

# 

# These results are from the current 50,200-row corrupted batch.

# 

# \## 5. LLM and Hybrid Evaluation Status

# 

# The earlier Gemini and hybrid metrics were produced using the previous corruption design, which contained 50,100 rows and different corruption categories.

# 

# Those results are not comparable to the revised 12-category experiment and are not reported as current results.

# 

# The LLM detector still needs to be rerun on the revised batch. Its successful and failed calls, sample composition, latency and confusion matrix must be recorded.

# 

# A hybrid pipeline combining the revised rule, ML and LLM outputs also needs to be rerun.

# 

# \## 6. Cost, Throughput and Scale

# 

# The following measurements have not yet been completed:

# 

# \- LLM cost per million rows.

# \- False-alarm rate on independently generated clean batches.

# \- Laptop processing throughput.

# 

# These values should not be estimated from the small sample run.

# 

# \### Proposed Scale Architecture

# 

# For a system processing 50 million rows per day across 120 customers:

# 

# 1\. Stream or batch ingestion with customer-specific schema validation.

# 2\. Cheap deterministic schema and row-level rules on every record.

# 3\. Batch statistics for distribution shifts and null spikes.

# 4\. ML anomaly scoring as a secondary signal.

# 5\. LLM review only for selected flagged examples or sampled batches.

# 6\. Per-customer monitoring, audit logs and versioned rules.

# 

# This architecture is a design proposal, not a load-tested result.

# 

# \## 7. Conclusion

# 

# On the controlled synthetic batch, the rule detector catches all 1,100 labelled row-level corruptions, and the schema check detects the renamed column.

# 

# Isolation Forest has low measured precision and recall.

# 

# A fresh LLM and hybrid experiment is still required for the revised corruption categories.

# 

# The rule-based layer is therefore the strongest currently measured component. However, the experiment does not establish production-wide generalization.



