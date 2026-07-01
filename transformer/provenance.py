"""
provenance.py — Provenance tracking for extracted candidate fields.

Every extracted field stores:
  • field:  the field name
  • source: the data source ("csv" or "resume")
  • method: the extraction method ("pandas_csv" or "regex")
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Source identifiers.
SOURCE_CSV = "csv"
SOURCE_RESUME = "resume"

# Method identifiers.
METHOD_CSV = "pandas_csv"
METHOD_RESUME = "regex"


def create_provenance_entry(
    field: str,
    source: str,
    method: str,
) -> dict[str, str]:
    """Create a single provenance record.

    Args:
        field: Field name (e.g. ``"skills"``).
        source: Data source identifier (e.g. ``"csv"``, ``"resume"``).
        method: Extraction method (e.g. ``"pandas_csv"``, ``"regex"``).

    Returns:
        Provenance dictionary.
    """
    return {
        "field": field,
        "source": source,
        "method": method,
    }


def build_provenance(
    csv_record: dict[str, Any] | None,
    resume_record: dict[str, Any] | None,
) -> list[dict[str, str]]:
    """Build the full provenance list for a merged candidate profile.

    Iterates over all fields present in each source record and creates
    provenance entries accordingly.

    Returns:
        List of provenance dictionaries.
    """
    entries: list[dict[str, str]] = []

    # CSV provenance.
    csv_fields = {
        "name": "full_name",
        "email": "emails",
        "phone": "phones",
        "current_company": "headline",
        "title": "headline",
    }
    if csv_record:
        for csv_key, canonical_field in csv_fields.items():
            value = csv_record.get(csv_key)
            if _is_present(value):
                entry = create_provenance_entry(canonical_field, SOURCE_CSV, METHOD_CSV)
                # Avoid duplicate provenance entries for the same canonical field.
                if not _entry_exists(entries, entry):
                    entries.append(entry)

    # Resume provenance.
    resume_fields = {
        "name": "full_name",
        "email": "emails",
        "phone": "phones",
        "skills": "skills",
        "education": "education",
        "experience": "experience",
    }
    if resume_record:
        for resume_key, canonical_field in resume_fields.items():
            value = resume_record.get(resume_key)
            if _is_present(value):
                entry = create_provenance_entry(canonical_field, SOURCE_RESUME, METHOD_RESUME)
                if not _entry_exists(entries, entry):
                    entries.append(entry)

    # Sort for deterministic output.
    entries.sort(key=lambda e: (e["field"], e["source"]))

    logger.info("Built %d provenance entries.", len(entries))
    return entries


# ── Private helpers ─────────────────────────────────────────────────────────

def _is_present(value: Any) -> bool:
    """Check if a value is meaningfully present."""
    if value is None:
        return False
    if isinstance(value, (list, dict)) and len(value) == 0:
        return False
    if isinstance(value, str) and not value.strip():
        return False
    return True


def _entry_exists(entries: list[dict[str, str]], candidate: dict[str, str]) -> bool:
    """Check if a provenance entry already exists in the list."""
    return any(
        e["field"] == candidate["field"] and e["source"] == candidate["source"]
        for e in entries
    )
