from project_a.tax_service import calculate_tax_from_details


def get_details(regime, investment):
    return {
        "salary_amount": 1000000,
        "salary_period": "annual",
        "age": 30,
        "tax_regime": regime,
        "financial_year": "2024-25",
        "residential_status": "non_resident",
        "section_80C": 0,
        "section_80CCD1B": investment,
    }


def test_old_regime_allows_80ccd1b_deduction():
    result = calculate_tax_from_details(get_details("old", 30000))

    assert result["section_80CCD1B_deduction"] == 30000
    assert result["taxable_income"] == 920000


def test_old_regime_caps_80ccd1b_at_50000():
    result = calculate_tax_from_details(get_details("old", 80000))

    assert result["section_80CCD1B_deduction"] == 50000
    assert result["taxable_income"] == 900000


def test_new_regime_does_not_allow_80ccd1b():
    result = calculate_tax_from_details(get_details("new", 50000))

    assert result["section_80CCD1B_deduction"] == 0


def test_zero_80ccd1b_investment():
    result = calculate_tax_from_details(get_details("old", 0))

    assert result["section_80CCD1B_deduction"] == 0
    assert result["taxable_income"] == 950000