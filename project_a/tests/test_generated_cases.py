
from decimal import Decimal

import pytest

from project_a.tax_service import calculate_tax_from_details


def generate_tax_cases():
    cases = []

    salaries = [
    100000, 200000, 250000, 300000,
    400000, 500000, 600000, 700000,
    750000, 775000, 800000, 900000,
    1000000, 1100000, 1200000, 1250000,
    1300000, 1400000, 1500000, 1600000,
    1800000, 2000000, 2200000, 2500000,
    3000000, 3500000, 4000000, 5000000
]

    financial_years = ["2024-25", "2025-26"]
    regimes = ["old", "new"]

    for year in financial_years:
        for regime in regimes:
            for salary in salaries:
                for age in [25, 65, 82]:
                    cases.append({
                        "salary_amount": salary,
                        "salary_period": "annual",
                        "age": age,
                        "tax_regime": regime,
                        "section_80C": 150000 if regime == "old" else 0,
                        "financial_year": year
                    })

    return cases


@pytest.mark.parametrize(
    "details",
    generate_tax_cases()
)
def test_generated_tax_cases(details):
    result = calculate_tax_from_details(details)

    assert result["taxable_income"] >= 0
    assert result["slab_tax"] >= 0
    assert result["section_87A_rebate"] >= 0
    assert result["cess"] >= 0
    assert result["final_tax_before_rounding"] >= 0

    assert result["financial_year"] == details["financial_year"]
    assert result["regime"] == details["tax_regime"]
