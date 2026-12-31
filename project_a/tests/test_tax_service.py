
from project_a.tax_service import calculate_tax_from_details


def test_new_regime_tax():
    result = calculate_tax_from_details({
        "salary_amount": 1200000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 150000,
        "residential_status": "resident"
    })

    assert result["taxable_income"] == 1125000
    assert result["slab_tax"] == 68750
    assert result["final_tax_before_rounding"] == 71500


def test_new_regime_rebate():
    result = calculate_tax_from_details({
        "salary_amount": 775000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 0,
        "residential_status": "resident"
    })

    assert result["taxable_income"] == 700000
    assert result["section_87A_rebate"] == 20000
    assert result["final_tax_before_rounding"] == 0


def test_missing_salary():
    result = calculate_tax_from_details({
        "salary_amount": None,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new"
    })

    assert "error" in result


def test_monthly_salary():
    result = calculate_tax_from_details({
        "salary_amount": 100000,
        "salary_period": "monthly",
        "age": 25,
        "tax_regime": "new"
    })

    assert "error" in result


def test_old_regime_requires_age():
    result = calculate_tax_from_details({
        "salary_amount": 1200000,
        "salary_period": "annual",
        "age": None,
        "tax_regime": "old",
        "section_80C": 100000
    })

    assert "error" in result


def test_fy_2025_26_new_regime_zero_tax():
    result = calculate_tax_from_details({
        "salary_amount": 1200000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 150000,
        "financial_year": "2025-26",
        "residential_status": "resident"
    })

    assert result["taxable_income"] == 1125000
    assert result["slab_tax"] == 52500
    assert result["section_87A_rebate"] == 52500
    assert result["final_tax_before_rounding"] == 0


def test_fy_2025_26_above_rebate_limit():
    result = calculate_tax_from_details({
        "salary_amount": 1300000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 0,
        "financial_year": "2025-26",
        "residential_status": "resident"
    })

    assert result["taxable_income"] == 1225000
    assert result["section_87A_rebate"] == 38750
    assert result["final_tax_before_rounding"] == 26000


def test_non_resident_not_eligible_for_rebate():
    result = calculate_tax_from_details({
        "salary_amount": 775000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 0,
        "residential_status": "non_resident"
    })

    assert result["section_87A_rebate"] == 0
    assert result["final_tax_before_rounding"] > 0


def test_missing_residential_status_no_rebate():
    result = calculate_tax_from_details({
        "salary_amount": 775000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 0
    })

    assert result["section_87A_rebate"] == 0
    assert result["final_tax_before_rounding"] > 0
