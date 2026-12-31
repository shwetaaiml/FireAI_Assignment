
import pytest
from unittest.mock import patch, MagicMock

from project_a.compiled_rules.llm_rule_compiler import (
    compile_tax_rules,
    validate_compiled_rules,
    RuleCompilerError,
)


VALID_RULES = {
    "financial_year": "2025-26",
    "regime": "new",
    "standard_deduction": 75000,
    "slabs": [
        {"upper_limit": 400000, "rate": 0.0},
        {"upper_limit": 800000, "rate": 0.05},
        {"upper_limit": None, "rate": 0.3},
    ],
    "rebate": {
        "income_limit": 1200000,
        "max_amount": 60000,
    },
    "deductions": {
        "section_80C_allowed": False,
        "section_80C_max": 0,
    },
}


def test_valid_rules_are_accepted():
    result = validate_compiled_rules(VALID_RULES)
    assert result == VALID_RULES


def test_invalid_regime_is_rejected():
    rules = VALID_RULES.copy()
    rules["regime"] = "other"

    with pytest.raises(RuleCompilerError):
        validate_compiled_rules(rules)


def test_non_increasing_slabs_are_rejected():
    rules = {
        **VALID_RULES,
        "slabs": [
            {"upper_limit": 800000, "rate": 0.05},
            {"upper_limit": 400000, "rate": 0.10},
            {"upper_limit": None, "rate": 0.30},
        ],
    }

    with pytest.raises(RuleCompilerError):
        validate_compiled_rules(rules)


def test_80c_limit_must_be_zero_when_not_allowed():
    rules = {
        **VALID_RULES,
        "deductions": {
            "section_80C_allowed": False,
            "section_80C_max": 150000,
        },
    }

    with pytest.raises(RuleCompilerError):
        validate_compiled_rules(rules)


def test_compiler_returns_validated_json():
    response = MagicMock()
    response.text = __import__("json").dumps(VALID_RULES)

    with patch(
        "project_a.compiled_rules.llm_rule_compiler."
        "client.models.generate_content",
        return_value=response,
    ):
        result = compile_tax_rules(
            source_text="Sample tax law source",
            financial_year="2025-26",
            regime="new",
        )

    assert result == VALID_RULES


def test_compiler_rejects_empty_source():
    with pytest.raises(RuleCompilerError):
        compile_tax_rules("", "2025-26", "new")

