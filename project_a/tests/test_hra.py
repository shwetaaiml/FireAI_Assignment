
from decimal import Decimal

from project_a.tax_service import calculate_hra_exemption


def base_details():
    return {
        "basic_salary": 600000,
        "dearness_allowance": 0,
        "da_forms_part_of_retirement_benefits": False,
        "hra_received": 180000,
        "rent_paid": 240000,
        "is_metro": True
    }


def test_hra_metro_city():
    result = calculate_hra_exemption(base_details(), "old")

    # Minimum of 180000, 180000, 300000
    assert result["exemption"] == Decimal("180000")


def test_hra_non_metro_city():
    details = base_details()
    details["is_metro"] = False

    result = calculate_hra_exemption(details, "old")

    # Minimum of 180000, 180000, 240000
    assert result["exemption"] == Decimal("180000")


def test_hra_rent_below_ten_percent_salary():
    details = base_details()
    details["rent_paid"] = 40000

    result = calculate_hra_exemption(details, "old")

    assert result["exemption"] == Decimal("0")


def test_hra_da_included():
    details = base_details()
    details["dearness_allowance"] = 100000
    details["da_forms_part_of_retirement_benefits"] = True

    result = calculate_hra_exemption(details, "old")

    assert result["eligible_salary"] == Decimal("700000")
    assert result["exemption"] == Decimal("170000")


def test_hra_new_regime_not_allowed():
    result = calculate_hra_exemption(base_details(), "new")

    assert result["exemption"] == Decimal("0")


def test_hra_missing_information():
    details = base_details()
    details["rent_paid"] = None

    result = calculate_hra_exemption(details, "old")

    assert result["error"] is not None
