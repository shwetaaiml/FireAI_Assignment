
from decimal import Decimal

import pytest

from project_a.tax_service import (
    calculate_80ccd2_deduction,
    calculate_tax_from_details
)


@pytest.mark.parametrize(
    "regime, employer_type, salary, contribution, expected",
    [
        ("old", "central_government", 1000000, 140000, 140000),
        ("old", "state_government", 1000000, 140000, 140000),
        ("old", "PSU_or_other", 1000000, 140000, 100000),
        ("new", "central_government", 1000000, 140000, 140000),
        ("new", "state_government", 1000000, 140000, 140000),
        ("new", "PSU_or_other", 1000000, 140000, 140000),
    ]
)
def test_80ccd2_applicable_rate(
    regime,
    employer_type,
    salary,
    contribution,
    expected
):
    details = {
        "section_80CCD2": contribution,
        "employer_nps_salary": salary,
        "employer_type": employer_type
    }

    result = calculate_80ccd2_deduction(details, regime)

    assert result["error"] is None
    assert result["deduction"] == Decimal(str(expected))


def test_80ccd2_deduction_cannot_exceed_limit():
    details = {
        "section_80CCD2": 200000,
        "employer_nps_salary": 1000000,
        "employer_type": "PSU_or_other"
    }

    result = calculate_80ccd2_deduction(details, "old")

    assert result["deduction"] == Decimal("100000")


def test_80ccd2_contribution_below_limit():
    details = {
        "section_80CCD2": 50000,
        "employer_nps_salary": 1000000,
        "employer_type": "PSU_or_other"
    }

    result = calculate_80ccd2_deduction(details, "old")

    assert result["deduction"] == Decimal("50000")


def test_80ccd2_zero_when_details_not_provided():
    result = calculate_80ccd2_deduction({}, "old")

    assert result["deduction"] == Decimal("0")
    assert result["error"] is None


def test_80ccd2_missing_contribution():
    details = {
        "employer_nps_salary": 1000000,
        "employer_type": "PSU_or_other"
    }

    result = calculate_80ccd2_deduction(details, "old")

    assert result["error"] is not None


def test_80ccd2_missing_eligible_salary():
    details = {
        "section_80CCD2": 50000,
        "employer_type": "PSU_or_other"
    }

    result = calculate_80ccd2_deduction(details, "old")

    assert result["error"] is not None


def test_80ccd2_invalid_employer_type():
    details = {
        "section_80CCD2": 50000,
        "employer_nps_salary": 1000000,
        "employer_type": "private"
    }

    result = calculate_80ccd2_deduction(details, "old")

    assert result["error"] is not None


@pytest.mark.parametrize(
    "contribution, salary",
    [
        (-1000, 1000000),
        (1000, -1000000),
        ("invalid", 1000000),
        (1000, "invalid"),
        ("NaN", 1000000),
        ("Infinity", 1000000),
    ]
)
def test_80ccd2_rejects_invalid_amounts(contribution, salary):
    details = {
        "section_80CCD2": contribution,
        "employer_nps_salary": salary,
        "employer_type": "PSU_or_other"
    }

    result = calculate_80ccd2_deduction(details, "old")

    assert result["error"] is not None


def test_80ccd2_is_included_in_tax_calculation():
    details = {
        "salary_amount": 1500000,
        "salary_period": "annual",
        "tax_regime": "old",
        "age": 30,
        "residential_status": "resident",
        "financial_year": "2024-25",
        "section_80CCD2": 100000,
        "employer_nps_salary": 1000000,
        "employer_type": "PSU_or_other"
    }

    result = calculate_tax_from_details(details)

    assert "error" not in result
    assert result["section_80CCD2_deduction"] == 100000.0
    assert result["taxable_income"] == 1350000.0
    assert any(
        rule["rule_id"] == "SECTION_80CCD_2"
        for rule in result["applied_rules"]
    )
