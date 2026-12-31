
import json
from unittest.mock import patch, MagicMock

from project_a.parser.llm_parser import (
    extract_tax_details,
    TaxParserError
)


def mock_response(data):
    response = MagicMock()
    response.text = json.dumps(data)
    return response


def test_parser_extracts_english_query():

    expected = {
        "salary_amount": 1200000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 150000,
        "financial_year": "2025-26",
        "residential_status": None
    }

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=mock_response(expected)
    ):
        result = extract_tax_details(
            "My annual salary is 12 lakh, age 25, "
            "80C investment 1.5 lakh, new regime, FY 2025-26."
        )

    assert result == expected


def test_parser_handles_missing_information():

    expected = {
        "salary_amount": 1200000,
        "salary_period": "annual",
        "age": None,
        "tax_regime": None,
        "section_80C": None,
        "financial_year": None,
        "residential_status": None
    }

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=mock_response(expected)
    ):
        result = extract_tax_details("My annual salary is 12 lakh.")

    assert result == expected


def test_parser_handles_hinglish_query():

    expected = {
        "salary_amount": 1200000,
        "salary_period": "annual",
        "age": None,
        "tax_regime": "new",
        "section_80C": None,
        "financial_year": None,
        "residential_status": None
    }

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=mock_response(expected)
    ):
        result = extract_tax_details(
            "Meri salary 12 lakh yearly hai aur mujhe new regime chahiye."
        )

    assert result == expected


def test_parser_invalid_json():

    response = MagicMock()
    response.text = "This is not valid JSON"

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=response
    ):
        try:
            extract_tax_details("Calculate my tax.")
            assert False, "Expected TaxParserError"
        except TaxParserError:
            pass


def test_parser_empty_response():

    response = MagicMock()
    response.text = ""

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=response
    ):
        try:
            extract_tax_details("Calculate my tax.")
            assert False, "Expected TaxParserError"
        except TaxParserError:
            pass


def test_parser_missing_keys():

    incomplete_data = {
        "salary_amount": 1200000,
        "salary_period": "annual"
    }

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=mock_response(incomplete_data)
    ):
        try:
            extract_tax_details("My salary is 12 lakh.")
            assert False, "Expected TaxParserError"
        except TaxParserError:
            pass


def test_parser_empty_query():

    try:
        extract_tax_details("")
        assert False, "Expected TaxParserError"
    except TaxParserError:
        pass
