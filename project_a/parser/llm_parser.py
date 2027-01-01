import json
from datetime import date
from decimal import Decimal

from google.genai import types
from project_a.llm_engine.gemini_client import client


class TaxParserError(Exception):
    """Raised when tax information cannot be extracted safely."""


REQUIRED_FIELDS = [
    "salary_amount",
    "salary_period",
    "age",
    "tax_regime",
    "section_80C",
    "financial_year",
    "residential_status",
    "basic_salary",
    "dearness_allowance",
    "da_forms_part_of_retirement_benefits",
    "hra_received",
    "rent_paid",
    "is_metro",
    "section_80D_self_family",
    "section_80D_parents",
    "self_family_senior_citizen",
    "parents_senior_citizen",
    "section_80CCD1B",
    "section_80CCD2",
    "employer_type",
    "employer_nps_salary",
    "home_loan_interest",
    "property_type",
    "loan_purpose",
    "loan_sanction_date",
    "home_loan_2l_conditions_met"
]


def extract_tax_details(user_query):

    if not isinstance(user_query, str) or not user_query.strip():
        raise TaxParserError("Please provide a valid tax query.")

    prompt = f"""
    You extract Indian income tax information.

    Return a JSON object containing exactly these fields:
    {", ".join(REQUIRED_FIELDS)}

    Rules:
    - Never guess missing information. Use null.
    - Convert lakh into rupees.
    - Amounts must be numeric.
    - salary_period: annual, monthly, or null.
    - tax_regime: old, new, or null.
    - residential_status: resident, non_resident, or null.
    - is_metro: true, false, or null.
    - Senior citizen fields: true, false, or null.
    - da_forms_part_of_retirement_benefits: true, false, or null.
    - Set this DA field to true only when DA forms part of
      retirement benefits.
    - Never assume this information if the user has not provided it.
    - employer_type: central_government, state_government,
      PSU_or_other, or null.
    - employer_nps_salary means annual eligible salary for
      employer NPS contribution calculation, based on Basic
      salary plus eligible DA forming part of retirement benefits.
    - Do not treat total salary or gross salary as eligible salary
      unless the user has explicitly provided the required components.
    - section_80CCD2 is the annual employer NPS contribution.
    - home_loan_interest is the annual interest amount paid on
      the housing loan, not the principal repayment.
    - property_type: self_occupied, let_out, or null.
    - loan_purpose: purchase_or_construction, repairs, or null.
    - loan_sanction_date: ISO date YYYY-MM-DD or null.
    - home_loan_2l_conditions_met: true, false, or null.
    - Set home_loan_2l_conditions_met to true only when the user
      explicitly confirms that all applicable legal conditions
      for the 2 lakh Section 24(b) limit are satisfied.
    - Set it to false when the user explicitly says they are not met.
    - Otherwise use null. Never independently assume eligibility.
    - Do not assume residency from nationality or location.
    - Do not calculate deductions. Only extract information.
    - If a value is ambiguous or contradictory, return null.
    - Return valid JSON only.

    User message: {user_query}
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )

        if not response or not response.text:
            raise TaxParserError("LLM returned an empty response.")

        result = json.loads(response.text)

        if not isinstance(result, dict):
            raise TaxParserError("LLM response must be a JSON object.")

        missing_keys = [
            field for field in REQUIRED_FIELDS
            if field not in result
        ]

        if missing_keys:
            raise TaxParserError(
                f"LLM response is missing fields: {missing_keys}"
            )

        if result["residential_status"] not in [
            "resident", "non_resident", None
        ]:
            raise TaxParserError("Invalid residential status.")

        if result["tax_regime"] not in ["old", "new", None]:
            raise TaxParserError("Invalid tax regime.")

        if result["salary_period"] not in [
            "annual", "monthly", None
        ]:
            raise TaxParserError("Invalid salary period.")

        if result["property_type"] not in [
            "self_occupied", "let_out", None
        ]:
            raise TaxParserError("Invalid property type.")

        if result["loan_purpose"] not in [
            "purchase_or_construction", "repairs", None
        ]:
            raise TaxParserError("Invalid loan purpose.")

        if result["employer_type"] not in [
            "central_government",
            "state_government",
            "PSU_or_other",
            None
        ]:
            raise TaxParserError("Invalid employer type.")

        numeric_fields = [
            "salary_amount",
            "section_80C",
            "basic_salary",
            "dearness_allowance",
            "hra_received",
            "rent_paid",
            "section_80D_self_family",
            "section_80D_parents",
            "section_80CCD1B",
            "section_80CCD2",
            "employer_nps_salary",
            "home_loan_interest"
        ]

        for field in numeric_fields:
            value = result[field]

            if value is not None:
                if isinstance(value, bool):
                    raise TaxParserError(
                        f"{field} must be numeric."
                    )

                try:
                    number = Decimal(str(value))
                except Exception:
                    raise TaxParserError(
                        f"{field} must be numeric."
                    )

                if not number.is_finite() or number < 0:
                    raise TaxParserError(
                        f"{field} must be a non-negative finite number."
                    )

        age = result["age"]

        if age is not None:
            if isinstance(age, bool) or not isinstance(age, int):
                raise TaxParserError("Age must be a valid integer.")

            if not 0 <= age <= 120:
                raise TaxParserError("Age must be between 0 and 120.")

        boolean_fields = [
            "is_metro",
            "self_family_senior_citizen",
            "parents_senior_citizen",
            "da_forms_part_of_retirement_benefits",
            "home_loan_2l_conditions_met"
        ]

        for field in boolean_fields:
            if result[field] is not None and not isinstance(
                result[field], bool
            ):
                raise TaxParserError(
                    f"Invalid value for {field}."
                )

        loan_date = result["loan_sanction_date"]

        if loan_date is not None:
            if not isinstance(loan_date, str):
                raise TaxParserError(
                    "Loan sanction date must be in YYYY-MM-DD format."
                )

            try:
                parsed_date = date.fromisoformat(loan_date)
            except ValueError as error:
                raise TaxParserError(
                    "Invalid loan sanction date. Use YYYY-MM-DD."
                ) from error

            if parsed_date.isoformat() != loan_date:
                raise TaxParserError(
                    "Loan sanction date must be in YYYY-MM-DD format."
                )

        return result

    except TaxParserError:
        raise

    except json.JSONDecodeError as error:
        raise TaxParserError(
            "LLM returned invalid JSON."
        ) from error

    except Exception as error:
        raise TaxParserError(
            "Unable to extract tax details. Please try again."
        ) from error


if __name__ == "__main__":

    query = (
        "My annual salary is 12 lakh, age 25, "
        "new regime for FY 2025-26."
    )

    try:
        print(json.dumps(extract_tax_details(query), indent=4))
    except TaxParserError as error:
        print("Parser Error:", error)