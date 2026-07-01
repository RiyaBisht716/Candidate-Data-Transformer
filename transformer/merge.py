"""
merge.py — Merge logic for combining candidate records from multiple sources.

Merge Policy:
  • Primary match key:  email
  • Fallback match key: name + phone
  • Priority:           CSV (structured) > Resume (unstructured)
  • On conflict:        Structured source wins
  • Duplicates:         Emails, phones, skills are deduplicated
"""

import copy
import hashlib
import logging
from typing import Any

from rapidfuzz import fuzz

from transformer.normalize import (
    normalize_emails,
    normalize_phones,
    normalize_skills,
    normalize_dates_in_entries,
)

logger = logging.getLogger(__name__)

# Minimum fuzzy-match score for name matching.
_NAME_MATCH_THRESHOLD = 85


def generate_candidate_id(*keys: str | None) -> str:
    """Generate a deterministic candidate ID from merge keys.

    Uses SHA-256 of the concatenated lowercase keys, truncated to 12 hex chars.
    """
    raw = "|".join((k or "").strip().lower() for k in keys)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def match_candidates(
    csv_record: dict[str, Any] | None,
    resume_record: dict[str, Any] | None,
) -> bool:
    """Determine whether a CSV record and resume record refer to the same person.

    Match criteria (in order):
      1. Exact email match (case-insensitive).
      2. Name fuzzy match (>= 85) AND phone digits match.

    Returns:
        ``True`` if records match.
    """
    if csv_record is None or resume_record is None:
        return False

    # Primary: email match.
    csv_email = (csv_record.get("email") or "").strip().lower()
    resume_email = (resume_record.get("email") or "").strip().lower()
    if csv_email and resume_email and csv_email == resume_email:
        logger.debug("Matched on email: %s", csv_email)
        return True

    # Fallback: name + phone.
    csv_name = (csv_record.get("name") or "").strip()
    resume_name = (resume_record.get("name") or "").strip()
    csv_phone = _digits_only(csv_record.get("phone"))
    resume_phone = _digits_only(resume_record.get("phone"))

    if csv_name and resume_name:
        name_score = fuzz.ratio(csv_name.lower(), resume_name.lower())
        if name_score >= _NAME_MATCH_THRESHOLD and csv_phone and resume_phone and csv_phone == resume_phone:
            logger.debug("Matched on name+phone: %s / %s", csv_name, resume_name)
            return True

    return False


def merge_records(
    csv_record: dict[str, Any] | None,
    resume_record: dict[str, Any] | None,
) -> dict[str, Any]:
    """Merge a CSV record and a resume record into one canonical profile.

    Priority: CSV fields take precedence.  Lists (emails, phones, skills,
    education, experience) are merged and deduplicated.

    Returns:
        Canonical candidate dictionary.
    """
    csv_data = copy.deepcopy(csv_record) if csv_record else {}
    resume_data = copy.deepcopy(resume_record) if resume_record else {}

    # ── Scalar fields (structured wins) ─────────────────────────────────
    full_name = _pick_scalar(csv_data.get("name"), resume_data.get("name"))
    headline = _pick_scalar(csv_data.get("title"), None)
    current_company = _pick_scalar(csv_data.get("current_company"), None)

    # ── List fields (merge + dedup) ─────────────────────────────────────
    raw_emails = [csv_data.get("email"), resume_data.get("email")]
    emails = normalize_emails(raw_emails)

    raw_phones = [csv_data.get("phone"), resume_data.get("phone")]
    phones = normalize_phones(raw_phones)

    raw_skills: list[str] = resume_data.get("skills", [])
    skills = normalize_skills(raw_skills)

    education = normalize_dates_in_entries(resume_data.get("education", []))
    experience = normalize_dates_in_entries(resume_data.get("experience", []))

    # ── Build headline from company + title if available ────────────────
    if current_company and headline:
        headline = f"{headline} at {current_company}"

    # ── Candidate ID ────────────────────────────────────────────────────
    primary_email = emails[0] if emails else None
    candidate_id = generate_candidate_id(primary_email, full_name)

    # ── Years of experience (placeholder — could be extracted) ──────────
    years_experience: int | None = _estimate_years(experience)

    canonical: dict[str, Any] = {
        "candidate_id": candidate_id,
        "full_name": full_name,
        "emails": emails,
        "phones": phones,
        "location": None,  # Not available in current sources.
        "links": [],       # GitHub/LinkedIn ignored per spec.
        "headline": headline,
        "years_experience": years_experience,
        "skills": skills,
        "experience": experience,
        "education": education,
    }

    logger.info("Merged canonical profile for candidate_id=%s (%s).", candidate_id, full_name)
    return canonical


# ── Private helpers ─────────────────────────────────────────────────────────

def _pick_scalar(primary: Any, secondary: Any) -> Any:
    """Return the primary value if truthy, else the secondary."""
    return primary if primary else secondary


def _digits_only(value: Any) -> str:
    """Strip all non-digit characters from a value."""
    if not value:
        return ""
    return "".join(c for c in str(value) if c.isdigit())


def _estimate_years(experience: list[dict[str, Any]]) -> int | None:
    """Best-effort estimate of years of experience from date ranges.

    Returns ``None`` if estimation is not possible.
    """
    import re
    years: set[int] = set()
    for entry in experience:
        dates = entry.get("dates") or ""
        found = re.findall(r"(\d{4})", dates)
        for y in found:
            years.add(int(y))

    if len(years) >= 2:
        return max(years) - min(years)
    return None
