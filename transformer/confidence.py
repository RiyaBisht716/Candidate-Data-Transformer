"""
confidence.py — Confidence scoring for candidate profile fields.

Confidence Policy:
  • CSV (structured) fields:    0.90
  • Resume (unstructured) fields: 0.60
  • Conflict (both sources, different values): 0.75
  • Overall confidence: arithmetic mean of all field confidences.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Base confidence scores by source.
CONFIDENCE_CSV: float = 0.90
CONFIDENCE_RESUME: float = 0.60
CONFIDENCE_CONFLICT: float = 0.75


def compute_field_confidence(
    field_name: str,
    csv_value: Any,
    resume_value: Any,
) -> float:
    """Compute the confidence score for a single field.

    Args:
        field_name: Name of the field (for logging).
        csv_value: Value from the CSV source (may be ``None``).
        resume_value: Value from the resume source (may be ``None``).

    Returns:
        Confidence float in [0.0, 1.0].
    """
    csv_present = _is_present(csv_value)
    resume_present = _is_present(resume_value)

    if csv_present and resume_present:
        # Both sources have the field — check for conflict.
        if _values_match(csv_value, resume_value):
            score = CONFIDENCE_CSV  # Agreement boosts confidence.
        else:
            score = CONFIDENCE_CONFLICT
            logger.debug(
                "Conflict on field '%s': csv=%s vs resume=%s → confidence=%.2f",
                field_name, csv_value, resume_value, score,
            )
    elif csv_present:
        score = CONFIDENCE_CSV
    elif resume_present:
        score = CONFIDENCE_RESUME
    else:
        score = 0.0

    return score


def compute_overall_confidence(field_scores: dict[str, float]) -> float:
    """Compute the overall candidate confidence as the mean of field scores.

    Only considers fields with a non-zero score.

    Returns:
        Overall confidence in [0.0, 1.0], rounded to 4 decimal places.
    """
    nonzero = [s for s in field_scores.values() if s > 0.0]
    if not nonzero:
        return 0.0
    return round(sum(nonzero) / len(nonzero), 4)


def score_candidate(
    csv_record: dict[str, Any] | None,
    resume_record: dict[str, Any] | None,
) -> dict[str, float]:
    """Score all standard fields for a merged candidate.

    Returns:
        Dictionary mapping field names to confidence scores, plus
        ``"overall_confidence"`` key.
    """
    csv_data = csv_record or {}
    resume_data = resume_record or {}

    # Fields to score and their source keys.
    fields = {
        "full_name": ("name", "name"),
        "emails": ("email", "email"),
        "phones": ("phone", "phone"),
        "headline": ("title", None),
        "skills": (None, "skills"),
        "education": (None, "education"),
        "experience": (None, "experience"),
    }

    scores: dict[str, float] = {}
    for field, (csv_key, resume_key) in fields.items():
        csv_val = csv_data.get(csv_key) if csv_key else None
        resume_val = resume_data.get(resume_key) if resume_key else None
        scores[field] = compute_field_confidence(field, csv_val, resume_val)

    scores["overall_confidence"] = compute_overall_confidence(scores)
    logger.info("Confidence scores computed — overall=%.4f", scores["overall_confidence"])
    return scores


# ── Private helpers ─────────────────────────────────────────────────────────

def _is_present(value: Any) -> bool:
    """Check if a value is meaningfully present (not None, not empty)."""
    if value is None:
        return False
    if isinstance(value, (list, dict)) and len(value) == 0:
        return False
    if isinstance(value, str) and not value.strip():
        return False
    return True


def _values_match(a: Any, b: Any) -> bool:
    """Check if two values are semantically equal (case-insensitive for strings)."""
    if isinstance(a, str) and isinstance(b, str):
        return a.strip().lower() == b.strip().lower()
    return a == b
