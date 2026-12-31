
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

## Run Tests

```bash
python -m pytest -v
```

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
- Corrupted dataset: 50,100 rows
- Ground-truth corrupted records: 1,300
- Corruption categories: 12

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
python project_b/llm_detector.py
python project_b/hybrid_detector.py
```

The LLM detector requires a valid Gemini API key and may be affected by API rate limits.

## Experimental Results

| Detection Method | F1-score |
|---|---:|
| Rule-Based | 0.9684 (macro average) |
| Isolation Forest | 0.0335 |
| Gemini LLM | 0.50 (limited sample) |
| Hybrid | 0.6753 |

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
