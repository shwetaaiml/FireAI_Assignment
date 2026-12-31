from project_a.tax_service import calculate_tax_from_details


def get_details(regime="old", self_family=20000, parents=30000,
                self_senior=False, parents_senior=False):

    return {
        "salary_amount": 1200000,
        "salary_period": "annual",
        "age": 30,
        "tax_regime": regime,
        "financial_year": "2024-25",
        "residential_status": "resident",
        "section_80C": 0,
        "section_80D_self_family": self_family,
        "section_80D_parents": parents,
        "self_family_senior_citizen": self_senior,
        "parents_senior_citizen": parents_senior
    }


def test_80d_normal_limits():
    result = calculate_tax_from_details(get_details())

    assert result["section_80D_deduction"] == 45000


def test_80d_senior_citizen_limits():
    result = calculate_tax_from_details(
        get_details(
            self_family=60000,
            parents=70000,
            self_senior=True,
            parents_senior=True
        )
    )

    assert result["section_80D_deduction"] == 100000


def test_80d_parents_senior_only():
    result = calculate_tax_from_details(
        get_details(
            self_family=20000,
            parents=60000,
            parents_senior=True
        )
    )

    assert result["section_80D_deduction"] == 70000


def test_80d_new_regime_not_allowed():
    result = calculate_tax_from_details(
        get_details(regime="new")
    )

    assert result["section_80D_deduction"] == 0


def test_80d_zero_amount():
    result = calculate_tax_from_details(
        get_details(self_family=0, parents=0)
    )

    assert result["section_80D_deduction"] == 0