"""
validator.py — Output validation for candidate profiles.

Validates:
  • Required fields are present
  • Data types are correct
  • Arrays contain expected types
  • Phone numbers are in E.164 format
  • Email addresses are properly formatted
  • Date strings follow YYYY-MM pattern

Never crashes — returns a list of validation warnings/errors.
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# E.164 phone pattern: +<country-code><number>, 7–15 digits total.
_E164_RE = re.compile(r"^\+\d{7,15}$")

# Basic email pattern.
_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

# YYYY-MM date pattern.
_DATE_RE = re.compile(r"^\d{4}-\d{2}$")


# ── Schema definition ──────────────────────────────────────────────────────

# Each entry: (field_name, required, expected_type, item_validator)
_CANONICAL_SCHEMA: list[tuple[str, bool, type | tuple[type, ...], str | None]] = [
    ("candidate_id", True, str, None),
    ("full_name", True, str, None),
    ("emails", True, list, "email"),
    ("phones", False, list, "phone"),
    ("location", False, (str, type(None)), None),
    ("links", False, list, None),
    ("headline", False, (str, type(None)), None),
    ("years_experience", False, (int, type(None)), None),
    ("skills", False, list, None),
    ("experience", False, list, None),
    ("education", False, list, None),
    ("provenance", False, list, None),
    ("overall_confidence", False, (float, int), None),
]


def validate_output(data: dict[str, Any]) -> list[str]:
    """Validate a candidate profile against the canonical schema.

    Args:
        data: The candidate profile dictionary to validate.

    Returns:
        List of validation error/warning messages.  Empty list means valid.
    """
    errors: list[str] = []

    if not isinstance(data, dict):
        errors.append("Output is not a dictionary.")
        return errors

    for field, required, expected_type, item_validator in _CANONICAL_SCHEMA:
        value = data.get(field)

        # Check required fields.
        if required and (value is None or (isinstance(value, (str, list)) and not value)):
            errors.append(f"Required field '{field}' is missing or empty.")
            continue

        if value is None:
            continue  # Optional field not present — fine.

        # Type check.
        if not isinstance(value, expected_type):
            errors.append(
                f"Field '{field}' has incorrect type: expected {expected_type}, "
                f"got {type(value).__name__}."
            )
            continue

        # Validate list items.
        if isinstance(value, list) and item_validator:
            for i, item in enumerate(value):
                item_errors = _validate_item(field, i, item, item_validator)
                errors.extend(item_errors)

    if errors:
        logger.warning("Validation found %d issue(s).", len(errors))
        for err in errors:
            logger.warning("  ‣ %s", err)
    else:
        logger.info("Validation passed — no issues found.")

    return errors


def _validate_item(field: str, index: int, item: Any, validator: str) -> list[str]:
    """Validate a single item within a list field.

    Returns:
        List of error messages.
    """
    errors: list[str] = []

    if validator == "email":
        if not isinstance(item, str):
            errors.append(f"{field}[{index}]: expected string, got {type(item).__name__}.")
        elif not _EMAIL_RE.match(item):
            errors.append(f"{field}[{index}]: invalid email format '{item}'.")

    elif validator == "phone":
        if not isinstance(item, str):
            errors.append(f"{field}[{index}]: expected string, got {type(item).__name__}.")
        elif not _E164_RE.match(item):
            errors.append(f"{field}[{index}]: invalid E.164 phone format '{item}'.")

    elif validator == "date":
        if not isinstance(item, str):
            errors.append(f"{field}[{index}]: expected string, got {type(item).__name__}.")
        elif not _DATE_RE.match(item):
            errors.append(f"{field}[{index}]: invalid date format '{item}' (expected YYYY-MM).")

    return errors


def validate_projected_output(data: dict[str, Any]) -> list[str]:
    """Light validation for projected (custom-schema) output.

    Checks:
      • Output is a dictionary.
      • Email fields (if present) are valid.
      • Phone fields (if present) are in E.164.

    Returns:
        List of validation error/warning messages.
    """
    errors: list[str] = []

    if not isinstance(data, dict):
        errors.append("Projected output is not a dictionary.")
        return errors

    for key, value in data.items():
        if value is None:
            continue

        # Check email-like fields.
        if "email" in key.lower() and isinstance(value, str):
            if not _EMAIL_RE.match(value):
                errors.append(f"Field '{key}': invalid email format '{value}'.")

        # Check phone-like fields.
        if "phone" in key.lower() and isinstance(value, str):
            if not _E164_RE.match(value):
                errors.append(f"Field '{key}': invalid E.164 phone format '{value}'.")

        # Check list fields for emails/phones.
        if isinstance(value, list):
            for i, item in enumerate(value):
                if "email" in key.lower() and isinstance(item, str):
                    if not _EMAIL_RE.match(item):
                        errors.append(f"{key}[{i}]: invalid email format '{item}'.")
                if "phone" in key.lower() and isinstance(item, str):
                    if not _E164_RE.match(item):
                        errors.append(f"{key}[{i}]: invalid E.164 phone format '{item}'.")

    if errors:
        logger.warning("Projected output validation found %d issue(s).", len(errors))
    else:
        logger.info("Projected output validation passed.")

    return errors
