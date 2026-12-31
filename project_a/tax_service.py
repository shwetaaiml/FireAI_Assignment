
from decimal import Decimal

from project_a.parser.llm_parser import extract_tax_details
from project_a.rules_engine.tax_calculator import calculate_slab_tax
from project_a.rules_engine.tax_config import TAX_CONFIG, CESS_RATE


def get_old_regime_slabs(age, year_config):

    slabs = year_config["slabs"]

    if age < 60:
        return slabs["below_60"]

    elif age < 80:
        return slabs["60_to_79"]

    return slabs["80_and_above"]


def calculate_tax_from_details(details):

    salary = details.get("salary_amount")
    regime = details.get("tax_regime")
    period = details.get("salary_period")
    age = details.get("age")
    investment_80c = details.get("section_80C") or 0
    residential_status = details.get("residential_status")

    financial_year = details.get("financial_year") or "2024-25"

    if financial_year not in TAX_CONFIG:
        return {"error": "Unsupported financial year."}

    if salary is None:
        return {"error": "Please provide your salary."}

    if period != "annual":
        return {"error": "Please provide annual salary."}

    if regime not in ["new", "old"]:
        return {"error": "Please specify old or new regime."}

    if residential_status not in ["resident", "non_resident", None]:
        return {"error": "Please provide a valid residential status."}

    try:
        salary = Decimal(str(salary))
        investment_80c = Decimal(str(investment_80c))
    except Exception:
        return {"error": "Please provide valid numeric values."}

    if not salary.is_finite() or not investment_80c.is_finite():
        return {"error": "Please provide finite numeric values."}

    if salary < 0 or investment_80c < 0:
        return {"error": "Salary and investment cannot be negative."}

    year_config = TAX_CONFIG[financial_year][regime]

    applied_rules = []

    # Standard deduction
    standard_deduction = year_config["standard_deduction"]
    taxable_income = salary - standard_deduction

    applied_rules.append({
        "rule_id": f"{regime.upper()}_STD_DEDUCTION_{financial_year}",
        "description": f"Standard deduction: Rs. {standard_deduction}"
    })

    # Section 80C
    if regime == "old":

        deduction_80c = min(
            investment_80c,
            year_config["section_80c_limit"]
        )

        taxable_income -= deduction_80c

        applied_rules.append({
            "rule_id": "OLD_80C",
            "description": f"80C deduction: Rs. {deduction_80c}"
        })

        if age is None:
            return {"error": "Age is required for old regime."}

        if not isinstance(age, int) or not 0 <= age <= 120:
            return {"error": "Please provide a valid age."}

        slabs = get_old_regime_slabs(age, year_config)

    else:

        slabs = year_config["slabs"]

        applied_rules.append({
            "rule_id": "NEW_80C_NOT_ALLOWED",
            "description": "Section 80C deduction is not available."
        })

    taxable_income = max(Decimal("0"), taxable_income)

    # Slab-wise tax calculation
    tax = calculate_slab_tax(taxable_income, slabs)

    # Section 87A rebate
    rebate_limit = year_config["rebate_limit"]
    max_rebate = year_config["max_rebate"]

    rebate = Decimal("0")

    if residential_status == "resident":

        if taxable_income <= rebate_limit:
            rebate = min(tax, max_rebate)

        elif regime == "new":
            # Marginal relief under the new regime
            excess_income = taxable_income - rebate_limit

            marginal_relief = max(
                Decimal("0"),
                tax - excess_income
            )

            rebate = min(tax, max_rebate, marginal_relief)

        applied_rules.append({
            "rule_id": "SECTION_87A",
            "description": f"Resident individual rebate: Rs. {rebate}"
        })

    else:

        applied_rules.append({
            "rule_id": "SECTION_87A_NOT_APPLICABLE",
            "description": (
                "Rebate not applied because residential status "
                "is non-resident or has not been provided."
            )
        })

    tax_after_rebate = tax - rebate

    # Health and Education Cess
    cess = tax_after_rebate * CESS_RATE

    applied_rules.append({
        "rule_id": "CESS_4_PERCENT",
        "description": "4% Health and Education Cess"
    })

    final_tax = tax_after_rebate + cess

    return {
        "financial_year": financial_year,
        "regime": regime,
        "residential_status": residential_status,
        "gross_salary": float(salary),
        "standard_deduction": float(standard_deduction),
        "taxable_income": float(taxable_income),
        "slab_tax": float(tax),
        "section_87A_rebate": float(rebate),
        "cess": float(cess),
        "final_tax_before_rounding": float(final_tax),
        "applied_rules": applied_rules
    }


def process_tax_query(user_query):

    details = extract_tax_details(user_query)

    result = calculate_tax_from_details(details)

    result["extracted_details"] = details

    return result


if __name__ == "__main__":

    query = (
        "My annual salary is 12 lakh, I am 25 years old, "
        "I am a resident of India, I invested 1.5 lakh in 80C "
        "and I want the new regime for financial year 2025-26."
    )

    result = process_tax_query(query)

    print("\nFINAL TAX REPORT")
    print("--------------------")

    for key, value in result.items():
        print(f"{key}: {value}")
