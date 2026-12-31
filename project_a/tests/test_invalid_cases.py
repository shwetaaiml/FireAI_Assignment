import pytest
from project_a.tax_service import calculate_tax_from_details


@pytest.mark.parametrize("salary", [-100000, -1])
def test_negative_salary(salary):
    details = {
        "salary_amount": salary,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 0,
        "financial_year": "2024-25"
    }

    result = calculate_tax_from_details(details)

    assert "error" in result


def test_unsupported_year():
    details = {
        "salary_amount": 1000000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 0,
        "financial_year": "2026-27"
    }

    result = calculate_tax_from_details(details)

    assert "error" in result


def test_invalid_regime():
    details = {
        "salary_amount": 1000000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "invalid",
        "section_80C": 0,
        "financial_year": "2024-25"
    }

    result = calculate_tax_from_details(details)

    assert "error" in result


def test_missing_salary():
    details = {
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 0,
        "financial_year": "2024-25"
    }

    result = calculate_tax_from_details(details)

    assert "error" in result