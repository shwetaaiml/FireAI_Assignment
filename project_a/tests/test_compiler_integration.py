from project_a.tax_service import calculate_tax_from_details


COMPILED_RULES = {
    "financial_year": "2025-26",
    "regime": "new",
    "standard_deduction": 75000,
    "slabs": [
        {"upper_limit": 400000, "rate": 0.0},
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


def test_main_engine_uses_compiled_rules():
    details = {
        "salary_amount": 600000,
        "salary_period": "annual",
        "tax_regime": "new",
        "financial_year": "2025-26",
        "residential_status": "non_resident",
    }

    result = calculate_tax_from_details(
        details,
        compiled_rules=COMPILED_RULES,
    )

    assert "error" not in result
    assert result["standard_deduction"] == 75000
    assert result["taxable_income"] == 525000
    assert result["slab_tax"] == 6250
    assert result["final_tax"] == 6500


def test_compiled_rules_reject_financial_year_mismatch():
    details = {
        "salary_amount": 600000,
        "salary_period": "annual",
        "tax_regime": "new",
        "financial_year": "2024-25",
        "residential_status": "non_resident",
    }

    result = calculate_tax_from_details(
        details,
        compiled_rules=COMPILED_RULES,
    )

    assert "error" in result
    assert "financial year does not match" in result["error"]