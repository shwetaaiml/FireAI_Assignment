
import json
from decimal import Decimal, InvalidOperation

from google.genai import types
from project_a.llm_engine.gemini_client import client


class RuleCompilerError(Exception):
    """Raised when generated tax rules are invalid."""
    pass


def validate_compiled_rules(rules):
    """Validate the structure and values of an LLM-generated ruleset."""

    required_keys = {
        "financial_year",
        "regime",
        "standard_deduction",
        "slabs",
        "rebate",
        "deductions",
    }

    if not isinstance(rules, dict):
        raise RuleCompilerError("Ruleset must be a JSON object.")

    if set(rules.keys()) != required_keys:
        raise RuleCompilerError("Ruleset contains missing or unexpected fields.")

    if not isinstance(rules["financial_year"], str):
        raise RuleCompilerError("Financial year must be a string.")

    if rules["regime"] not in ("old", "new"):
        raise RuleCompilerError("Regime must be old or new.")

    def valid_amount(value, field):
        if isinstance(value, bool):
            raise RuleCompilerError(f"{field} must be a non-negative number.")
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise RuleCompilerError(f"{field} must be a valid number.")

        if not amount.is_finite() or amount < 0:
            raise RuleCompilerError(f"{field} must be non-negative and finite.")

        return amount

    valid_amount(rules["standard_deduction"], "standard_deduction")

    slabs = rules["slabs"]
    if not isinstance(slabs, list) or not slabs:
        raise RuleCompilerError("Slabs must be a non-empty list.")

    previous_limit = Decimal("0")

    for index, slab in enumerate(slabs):
        if not isinstance(slab, dict):
            raise RuleCompilerError("Each slab must be an object.")

        if set(slab.keys()) != {"upper_limit", "rate"}:
            raise RuleCompilerError("Invalid slab fields.")

        rate = valid_amount(slab["rate"], "slab rate")
        if rate > 1:
            raise RuleCompilerError("Slab rate cannot exceed 1.")

        upper_limit = slab["upper_limit"]

        if upper_limit is None:
            if index != len(slabs) - 1:
                raise RuleCompilerError("Only the final slab can have no upper limit.")
        else:
            limit = valid_amount(upper_limit, "upper_limit")
            if limit <= previous_limit:
                raise RuleCompilerError("Slab limits must increase.")
            previous_limit = limit

    if slabs[-1]["upper_limit"] is not None:
        raise RuleCompilerError("The final slab must have a null upper_limit.")

    rebate = rules["rebate"]
    if not isinstance(rebate, dict):
        raise RuleCompilerError("Rebate must be an object.")

    if set(rebate.keys()) != {"income_limit", "max_amount"}:
        raise RuleCompilerError("Invalid rebate fields.")

    valid_amount(rebate["income_limit"], "rebate income_limit")
    valid_amount(rebate["max_amount"], "rebate max_amount")

    deductions = rules["deductions"]
    if not isinstance(deductions, dict):
        raise RuleCompilerError("Deductions must be an object.")

    if set(deductions.keys()) != {"section_80C_allowed", "section_80C_max"}:
        raise RuleCompilerError("Invalid deduction fields.")

    if not isinstance(deductions["section_80C_allowed"], bool):
        raise RuleCompilerError("section_80C_allowed must be true or false.")

    deduction_limit = valid_amount(
        deductions["section_80C_max"], "section_80C_max"
    )

    if not deductions["section_80C_allowed"] and deduction_limit != 0:
        raise RuleCompilerError(
            "80C limit must be zero when section 80C is not allowed."
        )

    return rules


def compile_tax_rules(source_text, financial_year, regime):
    """
    Ask Gemini to convert supplied tax-law material into declarative JSON.
    Generated rules are validated, never executed as code.
    """

    if not isinstance(source_text, str) or not source_text.strip():
        raise RuleCompilerError("Tax-law source text cannot be empty.")

    if regime not in ("old", "new"):
        raise RuleCompilerError("Regime must be old or new.")

    prompt = f"""
You are converting Indian individual income-tax law into a
declarative JSON ruleset.

Use ONLY the tax-law source text provided below.
Do not use outside knowledge. Do not fill gaps by guessing.
If the source does not clearly establish a required value,
return an error instead of inventing a value.

Return ONLY valid JSON with exactly these keys:

{{
  "financial_year": "{financial_year}",
  "regime": "{regime}",
  "standard_deduction": 0,
  "slabs": [
    {{"upper_limit": 300000, "rate": 0.0}},
    {{"upper_limit": null, "rate": 0.3}}
  ],
  "rebate": {{
    "income_limit": 0,
    "max_amount": 0
  }},
  "deductions": {{
    "section_80C_allowed": false,
    "section_80C_max": 0
  }}
}}

Rules:
- Slab upper_limit is cumulative taxable income.
- The final slab must have upper_limit null.
- Rates must be decimals: 5% = 0.05.
- All amounts must be in INR.
- Include only the requested financial year and regime.
- Do not generate Python code or extra fields.

Financial year: {financial_year}
Regime: {regime}

SOURCE TEXT:
{source_text}
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            ),
        )

        if not response or not response.text:
            raise RuleCompilerError("Gemini returned an empty response.")

        rules = json.loads(response.text)
        validate_compiled_rules(rules)

        if rules["financial_year"] != financial_year:
            raise RuleCompilerError("Generated financial year does not match request.")

        if rules["regime"] != regime:
            raise RuleCompilerError("Generated regime does not match request.")

        return rules

    except RuleCompilerError:
        raise
    except json.JSONDecodeError as error:
        raise RuleCompilerError("Gemini returned invalid JSON.") from error
    except Exception as error:
        raise RuleCompilerError("Could not compile tax rules.") from error
