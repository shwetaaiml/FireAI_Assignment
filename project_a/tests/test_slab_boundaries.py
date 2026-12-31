from decimal import Decimal
import pytest

from project_a.rules_engine.tax_calculator import calculate_slab_tax


FY_2025_26_NEW_SLABS = [
    (400000, Decimal("0.00")),
    (800000, Decimal("0.05")),
    (1200000, Decimal("0.10")),
    (1600000, Decimal("0.15")),
    (2000000, Decimal("0.20")),
    (2400000, Decimal("0.25")),
    (None, Decimal("0.30")),
]


@pytest.mark.parametrize(
    "income, expected_tax",
    [
        (400000, Decimal("0")),
        (400001, Decimal("0.05")),
        (800000, Decimal("20000")),
        (800001, Decimal("20000.10")),
        (1200000, Decimal("60000")),
        (1200001, Decimal("60000.15")),
        (1600000, Decimal("120000")),
        (2000000, Decimal("200000")),
        (2400000, Decimal("300000")),
    ],
)
def test_new_regime_slab_boundaries(income, expected_tax):
    result = calculate_slab_tax(income, FY_2025_26_NEW_SLABS)
    assert result == expected_tax