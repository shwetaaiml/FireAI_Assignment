
import json
import pytest
from unittest.mock import patch, MagicMock

from project_a.parser.llm_parser import (
    extract_tax_details,
    TaxParserError
)

# 50 English, Hinglish, incomplete, ambiguous
# and contradictory natural-language scenarios.

QUERIES = [
    "My annual salary is 12 lakh.",
    "I earn 15 lakh per year and I am 25 years old.",
    "Meri salary 12 lakh yearly hai.",
    "Meri monthly income 80000 rupees hai.",
    "I earn 1 lakh per month and want new regime.",
    "My age is 30 and salary is 9 lakh annually.",
    "I invested 1.5 lakh under section 80C.",
    "I want to calculate tax under old regime.",
    "Please calculate tax under new regime for FY 2025-26.",
    "My salary is 18 lakh per annum, age 28.",
    "Salary 10 lakh, old regime, 80C 100000.",
    "Meri annual income 8 lakh hai aur age 24 hai.",
    "I earn 75000 monthly and invested 50000 in 80C.",
    "Calculate my tax for financial year 2024-25.",
    "I am a resident and earn 12 lakh annually.",
    "I am a non resident with annual salary 20 lakh.",
    "I live in India and earn 10 lakh.",
    "I am an Indian citizen, calculate my income tax.",
    "My salary is 12 lakh and I am 35.",
    "I earn 6 lakh yearly under the new tax regime.",
    "My income is 90000 per month.",
    "Meri salary 50000 monthly hai aur age 22 hai.",
    "Tax calculate karo, salary 10 lakh hai.",
    "Mujhe old regime mein tax calculate karna hai.",
    "Meri income 15 lakh hai, 80C mein 1 lakh invest kiya.",
    "I earn twelve lakh annually.",
    "My annual CTC is 14 lakh.",
    "I receive 100000 rupees every month.",
    "Salary is 12 lakh, age not specified.",
    "I want tax calculation but I have not shared my salary.",
    "My salary is 10 lakh, but I do not know my age.",
    "I earn 12 lakh and have not selected a tax regime.",
    "Calculate tax for me.",
    "Income is 12 lakh and age is 29.",
    "I earn 12 lakh yearly and 80C investment is 1.5 lakh.",
    "My salary is 100000 monthly, old regime, FY 2025-26.",
    "Meri income 12 lakh hai, new regime chahiye.",
    "Meri salary 90000 per month hai, age 26 hai.",
    "80C investment 1 lakh hai, salary nahi batayi.",
    "I earn 10 lakh annually and want both regimes compared.",
    "My monthly salary is 1 lakh but annual salary is 15 lakh.",
    "I earn 8 lakh per year and 12 lakh per year.",
    "I am 25 years old and 40 years old.",
    "I want old regime and new regime at the same time.",
    "My salary is 12 lakh, but I have not confirmed the financial year.",
    "I earn 12 lakh annually, but my residential status is unclear.",
    "Meri salary monthly 1 lakh hai ya yearly 1 lakh, not sure.",
    "Income 10 lakh hai, age 30, regime abhi decide nahi ki.",
    "I am a non-resident and resident for the same tax calculation.",
    "Please calculate tax without assuming any missing details."
]

# Each query gets a mocked, structurally valid response.
# This tests all 50 query inputs without making live API calls.

@pytest.mark.parametrize("query", QUERIES)
def test_natural_language_query_schema(query):
    expected = {
        "salary_amount": None,
        "salary_period": None,
        "age": None,
        "tax_regime": None,
        "section_80C": None,
        "financial_year": None,
        "residential_status": None
    }

    response = MagicMock()
    response.text = json.dumps(expected)

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=response
    ):
        result = extract_tax_details(query)

    assert isinstance(result, dict)
    assert set(result.keys()) >= set(expected.keys())
    assert result["salary_period"] in ["annual", "monthly", None]
    assert result["tax_regime"] in ["old", "new", None]
    assert result["residential_status"] in [
        "resident", "non_resident", None
    ]
