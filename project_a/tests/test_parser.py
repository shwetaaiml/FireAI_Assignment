
import json
from unittest.mock import patch, MagicMock

from project_a.parser.llm_parser import (
    extract_tax_details,
    TaxParserError,
    REQUIRED_FIELDS
)


def mock_response(data):
    response = MagicMock()
    response.text = json.dumps(data)
    return response


def valid_data():
    return {field: None for field in REQUIRED_FIELDS}


def test_parser_extracts_english_query():

    expected = valid_data()
    expected.update({
        "salary_amount": 1200000,
        "salary_period": "annual",
        "age": 25,
        "tax_regime": "new",
        "section_80C": 150000,
        "financial_year": "2025-26"
    })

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

    expected = valid_data()
    expected.update({
        "salary_amount": 1200000,
        "salary_period": "annual"
    })

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=mock_response(expected)
    ):
        result = extract_tax_details("My annual salary is 12 lakh.")

    assert result == expected


def test_parser_handles_hinglish_query():

    expected = valid_data()
    expected.update({
        "salary_amount": 1200000,
        "salary_period": "annual",
        "tax_regime": "new"
    })

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=mock_response(expected)
    ):
        result = extract_tax_details(
            "Meri salary 12 lakh yearly hai aur mujhe new regime chahiye."
        )

    assert result == expected


def test_parser_extracts_additional_deduction_fields():

    expected = valid_data()
    expected.update({
        "hra_received": 120000,
        "rent_paid": 180000,
        "is_metro": True,
        "section_80D_self_family": 25000,
        "section_80CCD1B": 50000,
        "section_80CCD2": 60000,
        "home_loan_interest": 150000,
        "property_type": "self_occupied"
    })

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=mock_response(expected)
    ):
        result = extract_tax_details(
            "I receive HRA, pay rent and have medical insurance and NPS."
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


def test_parser_invalid_property_type():

    expected = valid_data()
    expected["property_type"] = "unknown"

    with patch(
        "project_a.parser.llm_parser.client.models.generate_content",
        return_value=mock_response(expected)
    ):
        try:
            extract_tax_details("Calculate tax.")
            assert False, "Expected TaxParserError"
        except TaxParserError:
            pass
