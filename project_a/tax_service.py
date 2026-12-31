
from decimal import Decimal, InvalidOperation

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


def calculate_hra_exemption(details, regime):

    zero = Decimal("0")

    if regime == "new":
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": None
        }

    hra_fields = [
        "basic_salary",
        "dearness_allowance",
        "da_forms_part_of_retirement_benefits",
        "hra_received",
        "rent_paid",
        "is_metro"
    ]

    if not any(details.get(field) is not None for field in hra_fields):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": None
        }

    required_fields = [
        "basic_salary",
        "hra_received",
        "rent_paid",
        "da_forms_part_of_retirement_benefits",
        "is_metro"
    ]

    for field in required_fields:
        if details.get(field) is None:
            return {
                "exemption": zero,
                "eligible_salary": zero,
                "error": f"Please provide {field} for HRA calculation."
            }

    da_part_of_retirement = details[
        "da_forms_part_of_retirement_benefits"
    ]

    is_metro = details["is_metro"]

    if not isinstance(da_part_of_retirement, bool):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": "Please clarify whether DA forms part of retirement benefits."
        }

    if not isinstance(is_metro, bool):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": "Please clarify whether the rented house is in a metro city."
        }

    try:
        basic_salary = Decimal(str(details["basic_salary"]))
        hra_received = Decimal(str(details["hra_received"]))
        rent_paid = Decimal(str(details["rent_paid"]))

        da_value = details.get("dearness_allowance")

        if da_part_of_retirement and da_value is None:
            return {
                "exemption": zero,
                "eligible_salary": zero,
                "error": "Please provide dearness allowance because it forms part of retirement benefits."
            }

        dearness_allowance = (
            Decimal(str(da_value))
            if da_value is not None
            else zero
        )

    except (InvalidOperation, ValueError, TypeError):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": "Please provide valid numeric HRA details."
        }

    values = [
        basic_salary,
        hra_received,
        rent_paid,
        dearness_allowance
    ]

    if any(not value.is_finite() for value in values):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": "HRA values must be finite numbers."
        }

    if any(value < zero for value in values):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": "HRA values cannot be negative."
        }

    eligible_salary = basic_salary

    if da_part_of_retirement:
        eligible_salary += dearness_allowance

    rent_excess = max(
        zero,
        rent_paid - (eligible_salary * Decimal("0.10"))
    )

    percentage = (
        Decimal("0.50")
        if is_metro
        else Decimal("0.40")
    )

    salary_limit = eligible_salary * percentage

    exemption = min(
        hra_received,
        rent_excess,
        salary_limit
    )

    return {
        "exemption": exemption,
        "eligible_salary": eligible_salary,
        "error": None
    }


def calculate_tax_from_details(details):

    salary = details.get("salary_amount")
    regime = details.get("tax_regime")
    period = details.get("salary_period")
    age = details.get("age")

    investment_80c = details.get("section_80C") or 0
    investment_80ccd1b = details.get("section_80CCD1B") or 0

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
        investment_80ccd1b = Decimal(str(investment_80ccd1b))

    except (InvalidOperation, ValueError, TypeError):
        return {"error": "Please provide valid numeric values."}

    values = [
        salary,
        investment_80c,
        investment_80ccd1b
    ]

    if any(not value.is_finite() for value in values):
        return {"error": "Please provide finite numeric values."}

    if any(value < 0 for value in values):
        return {"error": "Salary and investments cannot be negative."}

    year_config = TAX_CONFIG[financial_year][regime]

    applied_rules = []

    # Standard deduction
    standard_deduction = year_config["standard_deduction"]
    taxable_income = salary - standard_deduction

    applied_rules.append({
        "rule_id": f"{regime.upper()}_STD_DEDUCTION_{financial_year}",
        "description": f"Standard deduction: Rs. {standard_deduction}"
    })

    # HRA exemption
    hra_result = calculate_hra_exemption(details, regime)

    if hra_result["error"]:
        return {"error": hra_result["error"]}

    hra_exemption = hra_result["exemption"]
    eligible_hra_salary = hra_result["eligible_salary"]

    taxable_income -= hra_exemption

    if regime == "old":
        applied_rules.append({
            "rule_id": "OLD_HRA_EXEMPTION",
            "description": f"HRA exemption under Section 10(13A): Rs. {hra_exemption}"
        })
    else:
        applied_rules.append({
            "rule_id": "NEW_HRA_NOT_ALLOWED",
            "description": "HRA exemption is not available under the new regime."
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

        deduction_80c = Decimal("0")

        slabs = year_config["slabs"]

        applied_rules.append({
            "rule_id": "NEW_80C_NOT_ALLOWED",
            "description": "Section 80C deduction is not available."
        })

    # Section 80CCD(1B) - Additional NPS deduction
    deduction_80ccd1b = Decimal("0")

    if regime == "old":

        deduction_80ccd1b = min(
            investment_80ccd1b,
            Decimal("50000")
        )

        taxable_income -= deduction_80ccd1b

        applied_rules.append({
            "rule_id": "OLD_80CCD_1B",
            "description": (
                f"Additional NPS deduction under Section 80CCD(1B): "
                f"Rs. {deduction_80ccd1b}"
            )
        })

    else:

        applied_rules.append({
            "rule_id": "NEW_80CCD_1B_NOT_ALLOWED",
            "description": (
                "Section 80CCD(1B) deduction is not available "
                "under the new tax regime."
            )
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
        "hra_exemption": float(hra_exemption),
        "eligible_hra_salary": float(eligible_hra_salary),
        "section_80C_deduction": float(deduction_80c),
        "section_80CCD1B_deduction": float(deduction_80ccd1b),
        "section_80CCD1B_deduction": float(deduction_80ccd1b),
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
