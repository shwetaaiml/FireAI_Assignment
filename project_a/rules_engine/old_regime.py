from project_a.rules_engine.tax_calculator import calculate_slab_tax
from decimal import Decimal


def get_old_regime_slabs(age):

    if age < 60:
        exemption = 250000

    elif age < 80:
        exemption = 300000

    else:
        exemption = 500000

    return [
        (exemption, Decimal("0.00")),
        (500000, Decimal("0.05")),
        (1000000, Decimal("0.20")),
        (None, Decimal("0.30"))
    ]


def calculate_old_regime_tax(income, age):

    slabs = get_old_regime_slabs(age)

    return calculate_slab_tax(income, slabs)


if __name__ == "__main__":

    tax = calculate_old_regime_tax(
        600000, 25
    )

    print("Old Regime Tax:", tax)