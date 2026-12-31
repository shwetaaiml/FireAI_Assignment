
import json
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
    "residential_status"
]


def extract_tax_details(user_query):

    if not isinstance(user_query, str) or not user_query.strip():
        raise TaxParserError("Please provide a valid tax query.")

    prompt = f"""
    You are an information extraction assistant for an Indian income tax application.

    Extract these fields:
    salary_amount, salary_period, age, tax_regime,
    section_80C, financial_year, residential_status.

    Rules:
    - Never guess missing information.
    - Return null for missing information.
    - Convert lakh into rupees. Example: 12 lakh = 1200000.
    - salary_period must be annual, monthly, or null.
    - tax_regime must be old, new, or null.
    - residential_status must be resident, non_resident, or null.
    - Do not assume residential status from nationality or location.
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

        # Validate residential status
        residential_status = result["residential_status"]

        if residential_status not in [
            "resident",
            "non_resident",
            None
        ]:
            raise TaxParserError(
                "Invalid residential status returned by LLM."
            )

        return result

    except TaxParserError:
        raise

    except json.JSONDecodeError as error:
        raise TaxParserError("LLM returned invalid JSON.") from error

    except Exception as error:
        raise TaxParserError(
            "Unable to extract tax details. Please try again."
        ) from error


if __name__ == "__main__":

    query = (
        "My annual salary is 12 lakh, I am 25 years old, "
        "I invested 1.5 lakh in 80C and I want the new regime."
    )

    try:
        result = extract_tax_details(query)
        print(json.dumps(result, indent=4))

    except TaxParserError as error:
        print("Parser Error:", error)
