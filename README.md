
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

This runs the Project A test suite and the deterministic Project B profile, injector, ground-truth validation, rule detector and Isolation Forest detector. Gemini LLM and hybrid API experiments are excluded because they require a live API key and have variable rate limits/latency.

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

The project profiles the dataset, injects synthetic corruption and evaluates multiple detection approaches.

## Dataset

- Source: NYC Open Data
- Original sample: 50,000 rows
- Columns: 44
- Revised corrupted dataset: 50,200 rows
- Row-level ground-truth labels: 1,100 across 11 row-level categories
- One additional schema-level renamed-column issue
- Corruption categories: the 12 types listed in the assignment

## Detection Approaches

1. Rule-Based Detection
2. Isolation Forest
3. LLM-Based Detection using Gemini
4. Hybrid Detection Pipeline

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

The revised injector creates both row-level and schema-level ground truth for the 12 categories specified in the assignment. The LLM detector and hybrid detector are separate experiments and must be rerun after the revised batch is generated; previous LLM/hybrid result files refer to the earlier corruption design.

The LLM detector requires a valid Gemini API key and may be affected by API rate limits.

## Experimental Results

| Detection Method | F1-score |
|---|---:|
| Rule-Based | 1.0000 (macro average across 11 controlled row-level categories) |
| Isolation Forest | 0.0534 |
| Gemini LLM | Not rerun on revised corruption design |
| Hybrid | Not rerun on revised corruption design |

The methods have different evaluation scopes. Refer to `RESULTS_B.md` for detailed metrics and limitations.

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

# Project Structure

```text
FireAI_Assignment/
│
├── project_a/
│   ├── rules_engine/
│   ├── llm_engine/
│   ├── compiled_rules/
│   ├── parser/
│   └── tests/
│
├── project_b/
│   ├── data/
│   ├── download_data.py
│   ├── data_quality.py
│   ├── inject_corruption.py
│   ├── create_ground_truth.py
│   ├── rule_detector.py
│   ├── ml_detector.py
│   ├── llm_detector.py
│   └── hybrid_detector.py
│
├── RESULTS_A.md
├── RESULTS_B.md
├── DECISION_MATRIX.md
├── AI_USAGE.md
├── README.md
├── requirements.txt
└── .gitignore
```

---

# Documentation

- `RESULTS_A.md`: Project A results and observations.
- `RESULTS_B.md`: Project B experimental results.
- `DECISION_MATRIX.md`: Comparison of implementation approaches.
- `AI_USAGE.md`: AI tools and their usage during development.

---

# Limitations

- Project A does not yet implement every deduction and tax provision listed in the complete assignment requirements.
- Project B uses a 50,000-row sample rather than the complete NYC dataset.
- LLM experiments are limited by API availability and rate limits.
- The proposed large-scale architecture has not been load-tested.

All reported experimental results should be interpreted within their stated evaluation scope.


## Current experiment status

The revised Project B corruption injector and rule/ML detectors use the 12 categories from the assignment. LLM and hybrid result CSVs from the earlier injector were removed because they do not apply to the revised dataset. Run fresh LLM and hybrid experiments before reporting those metrics. Project A still has incomplete required deductions and official-calculator validation; see `RESULTS_A.md`.
