from decimal import Decimal


# New regime slabs for FY 2024-25
NEW_REGIME_SLABS = [
    (300000, Decimal("0.00")),
    (700000, Decimal("0.05")),
    (1000000, Decimal("0.10")),
    (1200000, Decimal("0.15")),
    (1500000, Decimal("0.20")),
    (None, Decimal("0.30"))
]


def calculate_slab_tax(income, slabs):

    income = Decimal(str(income))

    if income < 0:
        raise ValueError("Income cannot be negative")

    tax = Decimal("0")
    previous_limit = Decimal("0")

    for limit, rate in slabs:

        if limit is None:
            taxable_amount = max(
                income - previous_limit,
                Decimal("0")
            )
        else:
            limit = Decimal(str(limit))

            taxable_amount = max(
                min(income, limit) - previous_limit,
                Decimal("0")
            )

        tax += taxable_amount * rate

        if limit is None or income <= limit:
            break

        previous_limit = limit

    return tax
if __name__ == "__main__":

    result = calculate_slab_tax(
        600000,
        NEW_REGIME_SLABS
    )

    print("Tax:", result)