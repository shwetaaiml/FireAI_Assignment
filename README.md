# FireAI Assignment



An AI-assisted Python project containing two independent systems:



1. Indian Income Tax Calculation Engine

2. NYC 311 Data Quality Detection System



---



# Project A: Indian Income Tax Calculation Engine



## Overview



A Python-based tax calculation system designed to calculate income tax for salaried individuals under India's old and new tax regimes.



## Main Components



- Rule-based tax calculation engine.

- LLM-based natural-language tax query parser using Google Gemini.

- Structured tax configuration for multiple financial years.

- LLM-assisted rule compilation.

- Automated test suite.



## Technologies



- Python

- Decimal

- Google Gemini API

- pytest

- python-dotenv



## Reproduce deterministic local results



```bash

python run_reproducible.py

```



This runs the Project A test suite and the deterministic Project B profile, injector, ground-truth validation, rule detector and Isolation Forest detector.



Gemini LLM and hybrid API experiments are excluded because they require a live API key and may be affected by API rate limits and variable latency.



## API Configuration



Create a `.env` file in the project root:



```env

GEMINI_API_KEY=your_api_key_here

```



Never commit the actual API key.



---



# Project B: NYC 311 Data Quality Detection



## Overview



A data-quality detection system using NYC 311 service request data.



The project profiles real-world data, injects controlled synthetic corruption and evaluates multiple detection approaches.



## Dataset



**Official dataset:**

- Source: NYC Open Data.

- Dataset: 311 Service Requests from 2020 to Present.

- Filter: Records created during calendar year 2023.

- Official 2023 records: 3,224,723.

- Used for real-data quality auditing.



**Synthetic benchmark:**

- Original sample: 50,000 rows.

- Original columns: 44.

- Corrupted dataset: 50,200 rows.

- Row-level ground-truth labels: 1,100 across 11 corruption categories.

- One additional schema-level renamed-column issue.



The benchmark therefore contains 11 row-level corruption categories and one schema-level issue, representing 12 issue types in total.



The complete official dataset is approximately 1.97 GB and is not committed to this repository. The synthetic benchmark is used for controlled detector evaluation.



## Detection Approaches



- Rule-Based Detection

- Isolation Forest (Machine Learning)

- LLM-Based Detection using Gemini

- Hybrid Detection Pipeline



## Technologies



- Python

- Pandas

- NumPy

- Scikit-learn

- Google Gemini API

- Requests



## Run Project B



Run these commands from the project root in the given order:



```bash

python project_b/download_data.py

python project_b/data_quality.py

python project_b/inject_corruption.py

python project_b/create_ground_truth.py

python project_b/rule_detector.py

python project_b/ml_detector.py

```



For the Gemini experiment, configure a valid API key and run:



```bash

python project_b/llm_detector.py

```



After generating the detector outputs, run:



```bash

python project_b/hybrid_detector.py

```



The LLM detector requires a valid Gemini API key and may be affected by API rate limits.



## Official 2023 Dataset Audit



The official 2023 dataset was separately audited for:

- Record count and unique request IDs.

- Date validity.

- Closure dates earlier than creation dates.

- ZIP-code format quality.

- Geographic coordinate ranges.

- Missing and sparse fields.

- Borough and monthly record distributions.



The following helper scripts support this audit:



```bash

python project_b/download_full_2023.py

python project_b/audit_official_2023.py

python project_b/check_zip_quality.py

```



The full official dataset is downloaded locally and is excluded from Git because of its size.



## Experimental Results



Results below are measured on the revised synthetic benchmark unless another evaluation scope is specified.



| Detection Method | Precision | Recall | F1-score |

|---|---:|---:|---:|

| Rule-Based | 1.0000 | 1.0000 | 1.0000 |

| Isolation Forest | 0.0888 | 0.1073 | 0.0972 |

| Gemini LLM | 1.0000 | 0.0064 | 0.0126 |

| Hybrid | 0.4760 | 1.0000 | 0.6450 |



**Important evaluation notes:**



- Rule-based metrics are measured across 1,100 labelled corrupted rows and 11 row-level categories.

- Isolation Forest is an unsupervised baseline and produces a high number of false positives on this controlled benchmark.

- Full-benchmark Gemini metrics measure binary corruption detection. Its category prediction was incorrect for one detected corrupted row.

- A separate controlled Gemini evaluation used 21 records (11 corrupted and 10 clean), obtaining an F1-score of 0.6316.

- Hybrid detection combines rule, ML and LLM flags using an OR strategy. Its 1,211 false positives came from the ML detector.



These results apply to the specified synthetic benchmark and should not be interpreted as guaranteed performance on unseen real-world data.



Refer to `RESULTS_B.md` for detailed metrics, official dataset audit findings and limitations.



---



# Installation



## 1. Clone the Repository



```bash

git clone YOUR_PRIVATE_REPOSITORY_URL

cd FireAI_Assignment

```



## 2. Create Virtual Environment



```bash

python -m venv venv

```



Activate it on Windows:



```bash

venv\Scripts\activate

```



## 3. Install Dependencies



```bash

pip install -r requirements.txt

```



## 4. Configure Environment Variables



Create `.env` and add your Gemini API key:



```env

GEMINI_API_KEY=your_api_key_here

```



---



# Run Automated Tests



Run both project test suites:



```bash

python -m pytest project_a\tests project_b\tests -q

```



Latest test result: **479 passed**.



---



# Project Structure



```text

FireAI_Assignment/

|

|-- project_a/

|   |-- rules_engine/

|   |-- llm_engine/

|   |-- compiled_rules/

|   |-- parser/

|   |-- tests/

|   |-- compare_official.py

|   `-- data/

|

|-- project_b/

|   |-- data/

|   |-- tests/

|   |-- download_data.py

|   |-- download_full_2023.py

|   |-- data_quality.py

|   |-- audit_official_2023.py

|   |-- check_zip_quality.py

|   |-- inject_corruption.py

|   |-- create_ground_truth.py

|   |-- rule_detector.py

|   |-- ml_detector.py

|   |-- llm_detector.py

|   `-- hybrid_detector.py

|

|-- RESULTS_A.md

|-- RESULTS_B.md

|-- DECISION_MATRIX.md

|-- AI_USAGE.md

|-- README.md

|-- requirements.txt

`-- .gitignore

```



---



# Documentation



- `RESULTS_A.md`: Project A results and observations.

- `RESULTS_B.md`: Project B experimental results and official data audit.

- `DECISION_MATRIX.md`: Comparison of implementation approaches.

- `AI_USAGE.md`: AI tools and their usage during development.



---



# Limitations



- Project A does not yet implement every deduction and tax provision listed in the complete assignment requirements.

- Project B's controlled detector benchmark uses a 50,000-row sample rather than the complete NYC dataset.

- The official 2023 dataset audit is separate from the synthetic corruption benchmark.

- LLM experiments are limited by API availability and rate limits.

- The hybrid detector's false positives show that combining detectors does not automatically improve precision.

- The proposed large-scale architecture has not been load-tested.

- All reported experimental results should be interpreted within their stated evaluation scope.
