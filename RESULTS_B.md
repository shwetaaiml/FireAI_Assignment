
## 6. Cost, Throughput and Scale

### Measured Rule Detector Performance

The rule-based detector was executed on the 50,200-row corrupted dataset using the local Python environment.

| Metric | Result |
|---|---:|
| Rows processed | 50,200 |
| End-to-end runtime | 1.7598 seconds |
| Approximate throughput | 28,525.68 rows/second |
| Macro F1-score | 1.0000 |

Runtime was measured using Python's `time.perf_counter()` around the complete rule detector execution.

**Measurement note:** End-to-end runtime includes CSV loading, detection, metric calculation and report writing. Throughput is calculated as total rows divided by end-to-end runtime. It is a single local run, not a repeated benchmark or a production performance guarantee.

### Cost and Remaining Measurements

The following measurements remain incomplete:

- LLM cost per million rows.
- False-alarm rate on independently generated clean batches.
- Repeated-run performance variability.
- Production-scale throughput and load testing.

Gemini token usage and API cost were not exposed by the current client, so no cost estimate is claimed.

### Proposed Scale Architecture

For a system processing 50 million rows per day across 120 customers:

1. Stream or batch ingestion with customer-specific schema validation.
2. Cheap deterministic schema and row-level rules on every record.
3. Batch statistics for distribution shifts and null spikes.
4. ML anomaly scoring as a secondary signal.
5. LLM review only for selected flagged examples or sampled batches.
6. Per-customer monitoring, audit logs and versioned rules.

This architecture is a design proposal, not a load-tested result.
