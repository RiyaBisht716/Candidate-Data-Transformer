"""
test_normalize.py — Unit tests for the normalization module.
"""

import pytest
from transformer.normalize import (
    normalize_phone,
    normalize_date,
    normalize_skill,
    normalize_skills,
    normalize_country,
    normalize_email,
    normalize_emails,
    normalize_phones,
)


class TestNormalizePhone:
    """Tests for phone number normalization to E.164."""

    def test_indian_10_digit(self) -> None:
        assert normalize_phone("9876543210") == "+919876543210"

    def test_with_country_code(self) -> None:
        assert normalize_phone("+919876543210") == "+919876543210"

    def test_with_dashes(self) -> None:
        assert normalize_phone("987-654-3210", "IN") == "+919876543210"

    def test_us_number(self) -> None:
        result = normalize_phone("+12025551234")
        assert result == "+12025551234"

    def test_invalid_phone(self) -> None:
        assert normalize_phone("123") is None

    def test_none_input(self) -> None:
        assert normalize_phone(None) is None

    def test_empty_string(self) -> None:
        assert normalize_phone("") is None


class TestNormalizeDate:
    """Tests for date normalization to YYYY-MM."""

    def test_jan_2023(self) -> None:
        assert normalize_date("Jan 2023") == "2023-01"

    def test_january_2023(self) -> None:
        assert normalize_date("January 2023") == "2023-01"

    def test_mm_yyyy(self) -> None:
        assert normalize_date("01/2023") == "2023-01"

    def test_yyyy_mm(self) -> None:
        assert normalize_date("2023-01") == "2023-01"

    def test_bare_year(self) -> None:
        assert normalize_date("2023") == "2023-01"

    def test_none(self) -> None:
        assert normalize_date(None) is None

    def test_invalid(self) -> None:
        assert normalize_date("not a date") is None


class TestNormalizeSkill:
    """Tests for skill canonicalization."""

    def test_ml_alias(self) -> None:
        assert normalize_skill("ML") == "Machine Learning"

    def test_machine_learning(self) -> None:
        assert normalize_skill("machine learning") == "Machine Learning"

    def test_python3(self) -> None:
        assert normalize_skill("Python3") == "Python"

    def test_case_insensitive(self) -> None:
        assert normalize_skill("PYTHON") == "Python"

    def test_unknown_skill(self) -> None:
        # Unknown skills should be title-cased.
        result = normalize_skill("some obscure tool")
        assert result == "Some Obscure Tool"

    def test_fuzzy_match(self) -> None:
        # "javascrip" is close to "javascript" → "JavaScript".
        result = normalize_skill("javascrip")
        assert result == "JavaScript"


class TestNormalizeSkills:
    """Tests for skills list normalization and deduplication."""

    def test_dedup(self) -> None:
        result = normalize_skills(["ML", "Machine Learning", "machine learning"])
        assert result == ["Machine Learning"]

    def test_multiple(self) -> None:
        result = normalize_skills(["Python", "ML", "Docker"])
        assert "Python" in result
        assert "Machine Learning" in result
        assert "Docker" in result

    def test_empty(self) -> None:
        assert normalize_skills([]) == []


class TestNormalizeCountry:
    """Tests for country normalization to ISO-3166 Alpha-2."""

    def test_united_states(self) -> None:
        assert normalize_country("United States") == "US"

    def test_india(self) -> None:
        assert normalize_country("India") == "IN"

    def test_alpha2_passthrough(self) -> None:
        assert normalize_country("US") == "US"

    def test_none(self) -> None:
        assert normalize_country(None) is None


class TestNormalizeEmail:
    """Tests for email normalization."""

    def test_lowercase(self) -> None:
        assert normalize_email("John.Doe@Email.COM") == "john.doe@email.com"

    def test_trim(self) -> None:
        assert normalize_email("  user@test.com  ") == "user@test.com"

    def test_none(self) -> None:
        assert normalize_email(None) is None


class TestNormalizeEmails:
    """Tests for email list deduplication."""

    def test_dedup(self) -> None:
        result = normalize_emails(["A@B.com", "a@b.com", "c@d.com"])
        assert result == ["a@b.com", "c@d.com"]

    def test_none_entries(self) -> None:
        result = normalize_emails([None, "a@b.com", None])
        assert result == ["a@b.com"]


class TestNormalizePhones:
    """Tests for phone list normalization and deduplication."""

    def test_dedup(self) -> None:
        result = normalize_phones(["9876543210", "+919876543210"])
        assert len(result) == 1
        assert result[0] == "+919876543210"
