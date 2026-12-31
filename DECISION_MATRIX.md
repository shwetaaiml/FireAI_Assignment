## Decision Matrix



## 1. Project A: Indian Income Tax Calculation



| Approach | Strength | Limitation | Best Use |

|---|---|---|---|

| Hand-coded Rules | Deterministic calculations and traceable rules | Requires manual updates when tax laws change | Final tax calculation |

| LLM Query-Time | Understands natural-language queries | Model output can be inconsistent and API-dependent | Extracting user information |

| LLM-Compiled Rules | Can convert tax provisions into structured rules | Generated rules require validation | Assisting tax-rule updates |



### Experimental Evidence



- The automated test suite passed 372 tests.

- Rule compiler tests passed.

- The tax engine supports FY 2024-25 and FY 2025-26 configurations.

- A complete accuracy comparison against 30 official calculator cases has not yet been performed.

- A complete latency, cost and determinism comparison between all three approaches has not been performed.



### Decision



The hand-coded rules engine is recommended for final tax calculations because financial calculations require deterministic and traceable logic.



The LLM should primarily handle natural-language understanding and information extraction.



LLM-generated rules should never be used directly without validation and testing.



## 2. Project B: Data Quality Detection



| Approach | Measured F1-score | Strength | Limitation |

|---|---:|---|---|

| Rule-Based | 0.9684 | Detects predefined corruption patterns | Date logic checks generated false positives |

| Isolation Forest | 0.0335 | Identifies unusual data patterns | Poor performance on this synthetic dataset |

| Gemini LLM | 0.50 | Provides contextual analysis | Only 29 successful evaluations |

| Hybrid | 0.6753 | Achieved full recall in this experiment | Generated 1,250 false positives |



### Experimental Evidence



Dataset:

- 50,000 original records.

- 50,100 records after corruption injection.

- 1,300 ground-truth corrupted records.

- 12 corruption categories.



LLM evaluation:

- 30 rows sampled.

- 29 successful API calls.

- 1 failed API call.

- 50,070 rows not sampled.



Hybrid evaluation:

- True positives: 1,300.

- False positives: 1,250.

- False negatives: 0.

- Precision: 0.5098.

- Recall: 1.0000.

- F1-score: 0.6753.



The LLM and hybrid results have different evaluation scopes. They should not be treated as a controlled comparison of all methods.



### Decision



The rule-based detector is recommended as the primary data-quality validation method because it achieved the strongest measured performance in this experiment.



Isolation Forest can be used as a secondary anomaly signal.



LLM-based detection should be applied selectively to suspicious records because of API latency, cost and rate limits.



The current OR-based hybrid approach needs better false-positive control before production deployment.



## 3. Overall Recommendations



1. Use deterministic rules for financial calculations.

2. Use LLMs for natural-language understanding.

3. Validate generated tax rules before deployment.

4. Use rule-based validation as the primary data-quality layer.

5. Apply ML and LLM methods selectively.

6. Evaluate precision, recall, latency and cost before production deployment.

7. Revalidate tax configurations whenever applicable tax laws change.



## 4. Final Conclusion



For Project A, a deterministic rules engine supported by an LLM parser is the preferred architecture.



For Project B, rule-based detection is the strongest approach in the current experiment. ML and LLM methods can provide additional signals, but their contribution needs further evaluation.



The final architecture should prioritize correctness, explainability, reliability and controlled operating costs.
