# Decision Matrix

## Project A — Income-tax engine

| Component | Chosen approach | Evidence / reason | Current limitation |
|---|---|---|---|
| Final tax arithmetic | Rules | Decimal arithmetic and explicit slab configuration | Required deductions and surcharge are not all implemented |
| Natural-language extraction | LLM | Gemini parser extracts structured fields | Clarification flow for all missing/contradictory fields is incomplete |
| Rule updates | LLM-assisted compilation + human validation | Compiler emits structured JSON and validates its shape | Full executable compiled-rule path and three-way benchmark are incomplete |
| Tax-law audit trail | Rules | Applied rule identifiers are returned | Clause-level traceability is incomplete |

372 automated tests previously passed. These tests do not replace 30 official calculator comparisons or prove rupee-exact correctness for every required deduction.

## Project B — Data-quality detection

| Component | Chosen approach | Measured evidence | Limitation |
|---|---|---|---|
| Required-column rename detection | Schema rule | The revised schema check detected the missing `agency_name` column | One controlled schema corruption; clean-batch false-alarm rate not measured |
| 11 row-level corruption categories | Rules | Macro F1 = 1.0000 on the controlled injected batch | Rules directly target injected patterns; generalization to unseen corruption is unproven |
| Generic anomaly signal | Isolation Forest | Precision 0.0494, recall 0.0582, F1 = 0.0534 | Poor detection quality on this heterogeneous synthetic batch |
| LLM review | LLM | Earlier experiment: 29 successful calls from 30 sampled rows | Earlier run used a different corruption design and is not comparable to revised results |
| Hybrid pipeline | Hybrid | Earlier hybrid metrics are stale for the revised corruption design | Must be rerun after fresh LLM results are collected |

## Overall recommendation

- Use deterministic rules for tax arithmetic, but only after implementing and independently validating every required provision.
- Use an LLM for language understanding and selective investigation, not as the authority for financial arithmetic.
- Use schema and row-level rules as the first data-quality layer.
- Use ML and LLM outputs as secondary signals only when their incremental value is demonstrated.
- Keep all limitations visible; do not compare experiments with different evaluation scopes as if they were controlled head-to-head tests.
