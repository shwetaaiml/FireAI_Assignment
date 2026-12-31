from project_a.rules_engine.tax_calculator import (
    calculate_slab_tax,
    NEW_REGIME_SLABS
)


def calculate_new_regime_tax(income):

    return calculate_slab_tax(
        income,
        NEW_REGIME_SLABS
    )