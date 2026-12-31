
# AI Usage Documentation

## 1. AI Tools Used

The following AI tools were used during development:

- ChatGPT: Coding assistance, debugging, code explanations, test planning and documentation support.
- Google Gemini API: Natural-language tax query parsing and LLM-based data-quality detection.

## 2. Project A: Tax Calculation Engine

AI assistance was used for:

- Understanding the project requirements.
- Designing the natural-language query parser.
- Structuring tax-related input fields.
- Debugging parser implementation.
- Understanding tax calculation test cases.
- Reviewing implementation approaches.

Google Gemini API was integrated for extracting structured tax information from natural-language queries.

The tax calculation logic is implemented separately using Python rules and Decimal arithmetic.

## 3. Project B: Data Quality Detection

AI assistance was used for:

- Understanding data-quality concepts.
- Planning corruption categories.
- Developing and debugging detection scripts.
- Understanding Isolation Forest.
- Integrating the Gemini API for sample-based LLM detection.
- Creating the hybrid detection pipeline.
- Preparing experiment documentation.

The Gemini API was used for a limited sample-based detection experiment. Some requests failed because of API rate limits.

## 4. Human Validation

AI-generated suggestions and code were reviewed and tested during development.

Python scripts were executed to verify outputs.

Automated tests were run for Project A.

Project B detection outputs were evaluated against the generated corruption ground truth.

## 5. Limitations

- AI-generated code may require debugging and validation.
- LLM responses may vary.
- API rate limits can affect experiments.
- AI-generated suggestions are not treated as authoritative tax or production decisions.
- Final performance claims are based on the experiments actually executed.
