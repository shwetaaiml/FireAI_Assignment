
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

    da_part = details["da_forms_part_of_retirement_benefits"]
    is_metro = details["is_metro"]

    if not isinstance(da_part, bool) or not isinstance(is_metro, bool):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": "Please clarify HRA and DA details."
        }

    try:
        basic = Decimal(str(details["basic_salary"]))
        hra = Decimal(str(details["hra_received"]))
        rent = Decimal(str(details["rent_paid"]))
        da_value = details.get("dearness_allowance")

        if da_part and da_value is None:
            return {
                "exemption": zero,
                "eligible_salary": zero,
                "error": "Please provide dearness allowance."
            }

        da = Decimal(str(da_value)) if da_value is not None else zero

    except (InvalidOperation, ValueError, TypeError):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": "Please provide valid numeric HRA details."
        }

    values = [basic, hra, rent, da]

    if any(not value.is_finite() or value < zero for value in values):
        return {
            "exemption": zero,
            "eligible_salary": zero,
            "error": "HRA values must be finite and non-negative."
        }

    eligible_salary = basic + da if da_part else basic

    rent_excess = max(
        zero,
        rent - eligible_salary * Decimal("0.10")
    )

    percentage = Decimal("0.50") if is_metro else Decimal("0.40")

    exemption = min(
        hra,
        rent_excess,
        eligible_salary * percentage
    )

    return {
        "exemption": exemption,
        "eligible_salary": eligible_salary,
        "error": None
    }


def calculate_80d_deduction(details, regime):
    zero = Decimal("0")

    if regime == "new":
        return {"deduction": zero, "error": None}

    self_amount = details.get("section_80D_self_family")
    parents_amount = details.get("section_80D_parents")

    self_senior = details.get("self_family_senior_citizen")
    parents_senior = details.get("parents_senior_citizen")

    if self_amount is None and parents_amount is None:
        return {"deduction": zero, "error": None}

    if self_amount is None or parents_amount is None:
        return {
            "deduction": zero,
            "error": "Please provide both self/family and parents 80D amounts."
        }

    if not isinstance(self_senior, bool) or not isinstance(parents_senior, bool):
        return {
            "deduction": zero,
            "error": "Please clarify senior citizen status for both categories."
        }

    try:
        self_amount = Decimal(str(self_amount))
        parents_amount = Decimal(str(parents_amount))
    except (InvalidOperation, ValueError, TypeError):
        return {
            "deduction": zero,
            "error": "Please provide valid 80D amounts."
        }

    values = [self_amount, parents_amount]

    if any(not value.is_finite() or value < zero for value in values):
        return {
            "deduction": zero,
            "error": "80D amounts must be finite and non-negative."
        }

    self_limit = Decimal("50000") if self_senior else Decimal("25000")
    parents_limit = Decimal("50000") if parents_senior else Decimal("25000")

    deduction = min(self_amount, self_limit) + min(
        parents_amount, parents_limit
    )

    return {"deduction": deduction, "error": None}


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

    if age is not None and (
        not isinstance(age, int) or isinstance(age, bool) or not 0 <= age <= 120
    ):
        return {"error": "Please provide a valid age."}

    if regime == "old" and age is None:
        return {"error": "Age is required for old regime."}

    try:
        salary = Decimal(str(salary))
        investment_80c = Decimal(str(investment_80c))
        investment_80ccd1b = Decimal(str(investment_80ccd1b))
    except (InvalidOperation, ValueError, TypeError):
        return {"error": "Please provide valid numeric values."}

    values = [salary, investment_80c, investment_80ccd1b]

    if any(not value.is_finite() for value in values):
        return {"error": "Please provide finite numeric values."}

    if any(value < 0 for value in values):
        return {"error": "Salary and investments cannot be negative."}

    year_config = TAX_CONFIG[financial_year][regime]
    applied_rules = []

    standard_deduction = year_config["standard_deduction"]
    taxable_income = salary - standard_deduction

    applied_rules.append({
        "rule_id": f"{regime.upper()}_STD_DEDUCTION_{financial_year}",
        "description": f"Standard deduction: Rs. {standard_deduction}"
    })

    hra_result = calculate_hra_exemption(details, regime)

    if hra_result["error"]:
        return {"error": hra_result["error"]}

    hra_exemption = hra_result["exemption"]
    eligible_hra_salary = hra_result["eligible_salary"]

    taxable_income -= hra_exemption

    applied_rules.append({
        "rule_id": "HRA_EXEMPTION",
        "description": f"HRA exemption: Rs. {hra_exemption}"
    })

    if regime == "old":
        deduction_80c = min(
            investment_80c,
            year_config["section_80c_limit"]
        )

        slabs = get_old_regime_slabs(age, year_config)

        deduction_80ccd1b = min(
            investment_80ccd1b,
            Decimal("50000")
        )

    else:
        deduction_80c = Decimal("0")
        deduction_80ccd1b = Decimal("0")
        slabs = year_config["slabs"]

    taxable_income -= deduction_80c
    taxable_income -= deduction_80ccd1b

    applied_rules.append({
        "rule_id": "SECTION_80C",
        "description": f"80C deduction: Rs. {deduction_80c}"
    })

    applied_rules.append({
        "rule_id": "SECTION_80CCD_1B",
        "description": f"80CCD(1B) deduction: Rs. {deduction_80ccd1b}"
    })

    # Section 80D
    result_80d = calculate_80d_deduction(details, regime)

    if result_80d["error"]:
        return {"error": result_80d["error"]}

    deduction_80d = result_80d["deduction"]
    taxable_income -= deduction_80d

    applied_rules.append({
        "rule_id": "SECTION_80D",
        "description": f"80D deduction: Rs. {deduction_80d}"
    })

    taxable_income = max(Decimal("0"), taxable_income)

    tax = calculate_slab_tax(taxable_income, slabs)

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
        "description": f"87A rebate: Rs. {rebate}"
    })

    tax_after_rebate = tax - rebate
    cess = tax_after_rebate * CESS_RATE
    final_tax = tax_after_rebate + cess

    applied_rules.append({
        "rule_id": "CESS_4_PERCENT",
        "description": "4% Health and Education Cess"
    })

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
        "section_80D_deduction": float(deduction_80d),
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