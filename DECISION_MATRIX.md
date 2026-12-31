
# Decision Matrix

## 1. Project A: Indian Income Tax Calculation

| Approach | Accuracy | Explainability | Cost | Latency | Best Use |
|---|---|---|---|---|---|
| Hand-coded Rules | High when rules are correct | High | Low | Low | Final tax calculation |
| LLM Query-Time | Depends on model output | Medium | High | Medium | Understanding natural-language queries |
| LLM-Compiled Rules | Depends on generated rules and validation | High after validation | Medium | Medium | Converting tax provisions into structured rules |

### Decision

The hand-coded rules engine is preferred for final tax calculations because tax calculations require deterministic and traceable results.

The LLM can be used to understand natural-language user queries and extract structured information.

LLM-compiled rules can help generate or update rule configurations, but generated rules must be validated before production use.

## 2. Project B: Data Quality Detection

| Approach | Strength | Limitation | Best Use |
|---|---|---|---|
| Rule-Based | Detects known data-quality issues accurately | Requires predefined rules | Primary validation |
| Isolation Forest | Can identify unusual patterns | May miss specific corruption types | Secondary anomaly detection |
| LLM-Based | Can interpret complex and contextual issues | API cost, latency and rate limits | Investigating selected suspicious records |
| Hybrid | Combines multiple detection signals | Can increase false positives | Additional detection coverage |

### Decision

The rule-based detector is preferred as the primary detection method because it performed best on the injected corruption categories.

Isolation Forest can be used as a secondary signal for unusual patterns.

LLM-based detection can be applied selectively to suspicious records rather than every row.

The hybrid approach provides high recall in this experiment but needs better false-positive control.

## 3. Overall Recommendations

1. Prefer deterministic rules for financial calculations.
2. Use LLMs for natural-language understanding and assistance.
3. Validate generated rules before using them.
4. Use rule-based validation as the primary data-quality layer.
5. Apply ML and LLM methods selectively.
6. Monitor accuracy, latency, cost and false-positive rates before production deployment.
