from decimal import Decimal

from project_a.compiled_rules.llm_rule_compiler import (
    validate_compiled_rules,
    RuleCompilerError,
)


def calculate_compiled_slab_tax(income, rules):
    """
    Calculate slab tax using validated LLM-compiled rules.
    """

    validate_compiled_rules(rules)

    income = Decimal(str(income))

    if not income.is_finite() or income < 0:
        raise ValueError("Income must be a non-negative finite number.")

    tax = Decimal("0")
    previous_limit = Decimal("0")

    for slab in rules["slabs"]:
        upper_limit = slab["upper_limit"]
        rate = Decimal(str(slab["rate"]))

        if upper_limit is None:
            taxable_amount = max(
                income - previous_limit,
                Decimal("0")
            )
        else:
            limit = Decimal(str(upper_limit))

            taxable_amount = max(
                min(income, limit) - previous_limit,
                Decimal("0")
            )

        tax += taxable_amount * rate

        if upper_limit is None or income <= Decimal(str(upper_limit)):
            break

        previous_limit = Decimal(str(upper_limit))

    return tax