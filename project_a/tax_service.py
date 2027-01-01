from datetime import date
from decimal import Decimal, InvalidOperation

from project_a.parser.llm_parser import extract_tax_details
from project_a.rules_engine.tax_calculator import calculate_slab_tax
from project_a.rules_engine.tax_config import TAX_CONFIG, CESS_RATE
from project_a.compiled_rules.llm_rule_compiler import (
    validate_compiled_rules,
    RuleCompilerError,
)
from project_a.compiled_rules.compiled_tax_calculator import (
    calculate_compiled_slab_tax,
)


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


def calculate_80ccd2_deduction(details, regime):
    zero = Decimal("0")

    contribution = details.get("section_80CCD2")
    eligible_salary = details.get("employer_nps_salary")
    employer_type = details.get("employer_type")

    if contribution is None and eligible_salary is None:
        return {"deduction": zero, "error": None}

    if contribution is None or eligible_salary is None:
        return {
            "deduction": zero,
            "error": (
                "Please provide both employer NPS contribution "
                "and eligible salary."
            )
        }

    valid_employer_types = [
        "central_government",
        "state_government",
        "PSU_or_other"
    ]

    if employer_type not in valid_employer_types:
        return {
            "deduction": zero,
            "error": "Please provide a valid employer type."
        }

    try:
        contribution = Decimal(str(contribution))
        eligible_salary = Decimal(str(eligible_salary))

    except (InvalidOperation, ValueError, TypeError):
        return {
            "deduction": zero,
            "error": "Please provide valid 80CCD(2) amounts."
        }

    values = [contribution, eligible_salary]

    if any(not value.is_finite() or value < zero for value in values):
        return {
            "deduction": zero,
            "error": "80CCD(2) amounts must be finite and non-negative."
        }

    if regime == "new":
        rate = Decimal("0.14")

    elif employer_type in ["central_government", "state_government"]:
        rate = Decimal("0.14")

    else:
        rate = Decimal("0.10")

    deduction_limit = eligible_salary * rate

    deduction = min(
        contribution,
        deduction_limit
    )

    return {
        "deduction": deduction,
        "eligible_salary": eligible_salary,
        "applicable_rate": rate,
        "error": None
    }


def calculate_home_loan_deduction(details, regime):
    zero = Decimal("0")

    home_interest = details.get("home_loan_interest")
    property_type = details.get("property_type")

    # No home-loan information supplied.
    if home_interest is None and property_type is None:
        return {
            "deduction": zero,
            "error": None
        }

    if home_interest is None:
        return {
            "deduction": zero,
            "error": "Please provide annual home-loan interest."
        }

    if property_type is None:
        return {
            "deduction": zero,
            "error": "Please specify whether the property is self-occupied or let-out."
        }

    if property_type == "let_out":
        return {
            "deduction": zero,
            "error": (
                "Let-out property calculation is not supported yet. "
                "Please provide details for a self-occupied property."
            )
        }

    if property_type != "self_occupied":
        return {
            "deduction": zero,
            "error": "Please provide a valid property type."
        }

    try:
        interest = Decimal(str(home_interest))

    except (InvalidOperation, ValueError, TypeError):
        return {
            "deduction": zero,
            "error": "Please provide valid annual home-loan interest."
        }

    if not interest.is_finite() or interest < zero:
        return {
            "deduction": zero,
            "error": "Home-loan interest must be finite and non-negative."
        }

    # Self-occupied property interest deduction is not
    # available under the new tax regime.
    if regime == "new":
        return {
            "deduction": zero,
            "error": None
        }

    loan_purpose = details.get("loan_purpose")
    sanction_date_value = details.get("loan_sanction_date")

    if loan_purpose is None:
        return {
            "deduction": zero,
            "error": "Please specify whether the loan was for purchase/construction or repairs."
        }

    if loan_purpose not in ["purchase_or_construction", "repairs"]:
        return {
            "deduction": zero,
            "error": "Invalid home-loan purpose."
        }

    if sanction_date_value is None:
        return {
            "deduction": zero,
            "error": "Please provide the home-loan sanction date."
        }

    try:
        sanction_date = date.fromisoformat(str(sanction_date_value))

    except (ValueError, TypeError):
        return {
            "deduction": zero,
            "error": "Please provide the loan sanction date in YYYY-MM-DD format."
        }

    if sanction_date > date.today():
        return {
            "deduction": zero,
            "error": "Loan sanction date cannot be in the future."
        }

    # Repairs are subject to the lower limit.
    if loan_purpose == "repairs":
        limit = Decimal("30000")

    # Purchase/construction loan sanctioned before 1 April 1999.
    elif sanction_date < date(1999, 4, 1):
        limit = Decimal("30000")

    else:
        conditions_met = details.get("home_loan_2l_conditions_met")

        if conditions_met is None:
            return {
                "deduction": zero,
                "error": (
                    "Please confirm whether all applicable conditions "
                    "for the Section 24(b) Rs. 2 lakh limit are satisfied."
                )
            }

        if not isinstance(conditions_met, bool):
            return {
                "deduction": zero,
                "error": "Please clarify the Section 24(b) eligibility conditions."
            }

        if conditions_met:
            limit = Decimal("200000")
        else:
            limit = Decimal("30000")

    deduction = min(interest, limit)

    return {
        "deduction": deduction,
        "applicable_limit": limit,
        "error": None
    }

def calculate_surcharge(
    taxable_income,
    slab_tax,
    slabs,
    regime,
    compiled_rules=None
):
    zero = Decimal("0")

    taxable_income = Decimal(str(taxable_income))
    slab_tax = Decimal(str(slab_tax))

    fifty_lakh = Decimal("5000000")
    one_crore = Decimal("10000000")
    two_crore = Decimal("20000000")
    five_crore = Decimal("50000000")

    if taxable_income <= fifty_lakh:
        return {
            "surcharge": zero,
            "rate": zero,
            "marginal_relief": zero
        }

    elif taxable_income <= one_crore:
        rate = Decimal("0.10")
        threshold = fifty_lakh
        previous_rate = zero

    elif taxable_income <= two_crore:
        rate = Decimal("0.15")
        threshold = one_crore
        previous_rate = Decimal("0.10")

    elif taxable_income <= five_crore:
        rate = Decimal("0.25")
        threshold = two_crore
        previous_rate = Decimal("0.15")

    elif regime == "new":
        rate = Decimal("0.25")
        threshold = two_crore
        previous_rate = Decimal("0.15")

    else:
        rate = Decimal("0.37")
        threshold = five_crore
        previous_rate = Decimal("0.25")

    raw_surcharge = slab_tax * rate

    if compiled_rules is not None:
        tax_at_threshold = calculate_compiled_slab_tax(
            threshold,
            compiled_rules
        )
    else:
        tax_at_threshold = calculate_slab_tax(
            threshold,
            slabs
        )

    tax_with_previous_surcharge = (
        tax_at_threshold * (Decimal("1") + previous_rate)
    )

    maximum_tax_with_marginal_relief = (
        tax_with_previous_surcharge
        + taxable_income
        - threshold
    )

    tax_with_current_surcharge = slab_tax + raw_surcharge

    marginal_relief = max(
        zero,
        tax_with_current_surcharge
        - maximum_tax_with_marginal_relief
    )

    surcharge = max(
        zero,
        raw_surcharge - marginal_relief
    )

    return {
        "surcharge": surcharge,
        "rate": rate,
        "marginal_relief": marginal_relief
    }
def calculate_tax_from_details(details, compiled_rules=None):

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
        not isinstance(age, int)
        or isinstance(age, bool)
        or not 0 <= age <= 120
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

    if compiled_rules is not None:
        try:
            validate_compiled_rules(compiled_rules)
        except (RuleCompilerError, TypeError, ValueError) as exc:
            return {"error": f"Invalid compiled rules: {exc}"}

        if compiled_rules["financial_year"] != financial_year:
            return {"error": "Compiled rules financial year does not match."}

        if compiled_rules["regime"] != regime:
            return {"error": "Compiled rules regime does not match."}

        if regime != "new":
            return {
                "error": (
                    "Compiled mode currently supports only the new regime. "
                    "Age-wise old regime rules are not yet supported."
                )
            }

    applied_rules = []

    # Standard deduction
    standard_deduction = (
        Decimal(str(compiled_rules["standard_deduction"]))
        if compiled_rules is not None
        else year_config["standard_deduction"]
    )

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

    applied_rules.append({
        "rule_id": "HRA_EXEMPTION",
        "description": f"HRA exemption: Rs. {hra_exemption}"
    })

    # Section 80C and 80CCD(1B)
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

        if compiled_rules is not None:
            slabs = [
                (
                    Decimal(str(slab["upper_limit"]))
                    if slab["upper_limit"] is not None
                    else None,
                    Decimal(str(slab["rate"]))
                )
                for slab in compiled_rules["slabs"]
            ]
        else:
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

    # Section 80CCD(2) - Employer NPS contribution
    result_80ccd2 = calculate_80ccd2_deduction(details, regime)

    if result_80ccd2["error"]:
        return {"error": result_80ccd2["error"]}

    deduction_80ccd2 = result_80ccd2["deduction"]

    eligible_nps_salary = result_80ccd2.get(
        "eligible_salary",
        Decimal("0")
    )

    nps_rate = result_80ccd2.get(
        "applicable_rate",
        Decimal("0")
    )

    taxable_income -= deduction_80ccd2

    applied_rules.append({
        "rule_id": "SECTION_80CCD_2",
        "description": (
            f"Employer NPS deduction: Rs. {deduction_80ccd2}"
        )
    })

    # Section 24(b) - Self-occupied home-loan interest
    result_home_loan = calculate_home_loan_deduction(
        details,
        regime
    )

    if result_home_loan["error"]:
        return {"error": result_home_loan["error"]}

    home_loan_deduction = result_home_loan["deduction"]

    taxable_income -= home_loan_deduction

    applied_rules.append({
        "rule_id": "SECTION_24B",
        "description": (
            f"Self-occupied home-loan interest deduction: "
            f"Rs. {home_loan_deduction}"
        )
    })

    # Taxable income cannot be negative
    taxable_income = max(
        Decimal("0"),
        taxable_income
    )

    # Calculate slab tax
    if compiled_rules is not None:
        tax = calculate_compiled_slab_tax(
            taxable_income,
            compiled_rules
        )
    else:
        tax = calculate_slab_tax(
            taxable_income,
            slabs
        )

    # Section 87A rebate
    rebate_limit = (
        Decimal(str(compiled_rules["rebate"]["income_limit"]))
        if compiled_rules is not None
        else year_config["rebate_limit"]
    )
    max_rebate = (
        Decimal(str(compiled_rules["rebate"]["max_amount"]))
        if compiled_rules is not None
        else year_config["max_rebate"]
    )

    rebate = Decimal("0")

    if residential_status == "resident":

        if taxable_income <= rebate_limit:

            rebate = min(
                tax,
                max_rebate
            )

        elif regime == "new":

            excess_income = taxable_income - rebate_limit

            marginal_relief = max(
                Decimal("0"),
                tax - excess_income
            )

            rebate = min(
                tax,
                max_rebate,
                marginal_relief
            )

    applied_rules.append({
        "rule_id": "SECTION_87A",
        "description": f"87A rebate: Rs. {rebate}"
    })
    # Surcharge and Marginal Relief
    tax_after_rebate = tax - rebate

    surcharge_result = calculate_surcharge(
      taxable_income,
      tax_after_rebate,
      slabs,
      regime,
      compiled_rules
 )
    surcharge = surcharge_result["surcharge"]
    surcharge_rate = surcharge_result["rate"]
    marginal_relief = surcharge_result["marginal_relief"]

    tax_after_surcharge = tax_after_rebate + surcharge

    applied_rules.append({
        "rule_id": "SURCHARGE",
        "description": f"Surcharge: Rs. {surcharge}"
    })

    applied_rules.append({
        "rule_id": "SURCHARGE_MARGINAL_RELIEF",
        "description": f"Marginal relief: Rs. {marginal_relief}"
    })

        # Health and Education Cess
    cess = tax_after_surcharge * CESS_RATE
    final_tax = tax_after_surcharge + cess

    applied_rules.append({
        "rule_id": "CESS_4_PERCENT",
        "description": "4% Health and Education Cess"
    })
    
    return {
        "financial_year": financial_year,
        "tax_regime": regime,
        "salary": float(salary),
        "standard_deduction": float(standard_deduction),
        "hra_exemption": float(hra_exemption),
        "section_80C_deduction": float(deduction_80c),
        "section_80CCD1B_deduction": float(deduction_80ccd1b),
        "section_80D_deduction": float(deduction_80d),
        "section_80CCD2_deduction": float(deduction_80ccd2),
        "home_loan_deduction": float(home_loan_deduction),
        "taxable_income": float(taxable_income),
        "slab_tax": float(tax),
        "regime": regime,
        "tax_before_rebate": float(tax),
        "final_tax_before_rounding": float(final_tax),
        "section_87A_rebate": float(rebate),
        "rebate_87A": float(rebate),
        "surcharge": float(surcharge),
        "surcharge_rate": float(surcharge_rate),
        "marginal_relief": float(marginal_relief),
        "cess": float(cess),
        "final_tax": float(final_tax),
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
   