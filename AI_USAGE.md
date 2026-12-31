# \# AI Usage Documentation

# 

# \## 1. AI Tools Used

# 

# The following AI tools were used during development:

# 

# \- \*\*ChatGPT:\*\* Coding assistance, debugging, code explanations, test planning and documentation support.

# \- \*\*Google Gemini API:\*\* Natural-language tax query parsing and sample-based LLM data-quality detection experiments.

# 

# \## 2. Project A: Tax Calculation Engine

# 

# AI assistance was used for:

# 

# \- Understanding the project requirements.

# \- Designing the natural-language query parser.

# \- Structuring tax-related input fields.

# \- Debugging parser implementation.

# \- Understanding tax calculation test cases.

# \- Reviewing implementation approaches.

# 

# Google Gemini API was integrated to extract structured tax information from natural-language queries.

# 

# The tax calculation logic is implemented separately using Python rules and Decimal arithmetic. LLM-generated information is not treated as the final authority for tax calculations.

# 

# \## 3. Project B: Data Quality Detection

# 

# AI assistance was used for:

# 

# \- Understanding data-quality concepts.

# \- Planning corruption categories.

# \- Developing and debugging detection scripts.

# \- Understanding Isolation Forest.

# \- Integrating the Gemini API for sample-based LLM detection.

# \- Developing the hybrid detection approach.

# \- Preparing experiment documentation.

# 

# A preliminary Gemini experiment was conducted on 21 records from the revised corruption batch. It achieved an F1-score of 0.7059.

# 

# The hybrid detector combined rule-based, ML and Gemini predictions using an OR-based approach. It achieved an F1-score of 0.6410, with 1,232 false positives.

# 

# These experiments have limitations: the Gemini sample was small, and the rule detector already identified all injected corruptions.

# 

# \## 4. Example of an AI Limitation Caught During Review

# 

# An initial AI-assisted Project B implementation used corruption categories that did not match all 12 categories listed in the assignment PDF.

# 

# This issue was caught by comparing the injector and detector against the original assignment requirements.

# 

# The injector and rule detector were revised to cover the requested categories. The revised rule detector was then executed against the generated ground truth.

# 

# \## 5. Human Validation

# 

# AI-generated suggestions and code were reviewed and tested during development.

# 

# \- Python scripts were executed to verify outputs.

# \- Automated tests were run.

# \- Project B detection outputs were evaluated against generated corruption ground truth.

# \- Results and limitations were documented separately.

# \- Experimental results were not treated as proof of production-wide performance.

# 

# \## 6. Limitations

# 

# \- AI-generated code may require debugging and independent validation.

# \- LLM responses may vary.

# \- API rate limits can affect experiments.

# \- The Gemini experiment covered only a small sample.

# \- LLM and hybrid results from different corruption designs are not directly comparable.

# \- Token usage and API cost were not exposed by the current Gemini client.

# \- Some assignment experiments and performance measurements are still pending.

# 

# Final performance claims are based only on the experiments actually executed and documented.

