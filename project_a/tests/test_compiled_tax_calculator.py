from decimal import Decimal

import pytest

from project_a.compiled_rules.compiled_tax_calculator import (
    calculate_compiled_slab_tax,
)


RULES = {
    "financial_year": "2025-26",
    "regime": "new",
    "standard_deduction": 75000,
    "slabs": [
        {"upper_limit": 400000, "rate": 0.00},
        {"upper_limit": 800000, "rate": 0.05},
        {"upper_limit": None, "rate": 0.30},
    ],
    "rebate": {
        "income_limit": 1200000,
        "max_amount": 60000,
    },
    "deductions": {
        "section_80C_allowed": False,
        "section_80C_max": 0,
    },
}


def test_zero_income():
    assert calculate_compiled_slab_tax(0, RULES) == Decimal("0")


def test_income_in_first_slab():
    assert calculate_compiled_slab_tax(300000, RULES) == Decimal("0")


def test_income_in_second_slab():
    assert calculate_compiled_slab_tax(600000, RULES) == Decimal("10000.00")


def test_income_in_final_slab():
    assert calculate_compiled_slab_tax(1000000, RULES) == Decimal("80000.00")


def test_negative_income_is_rejected():
    with pytest.raises(ValueError):
        calculate_compiled_slab_tax(-1000, RULES)


def test_invalid_rules_are_rejected():
    invalid_rules = {
        **RULES,
        "regime": "invalid",
    }

    with pytest.raises(Exception):
        calculate_compiled_slab_tax(500000, invalid_rules)