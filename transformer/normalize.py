"""
normalize.py — Field normalization for candidate data.

Provides deterministic normalization for:
  • Phone numbers  → E.164 format (default region: IN)
  • Dates          → YYYY-MM format
  • Skills         → Canonical skill names via alias mapping + fuzzy match
  • Countries      → ISO-3166 Alpha-2 codes
  • Emails         → Lowercase, trimmed, deduplicated
"""

import logging
import re
from typing import Any

import phonenumbers
import pycountry
from dateutil import parser as dateutil_parser
from rapidfuzz import fuzz

logger = logging.getLogger(__name__)

# ── Skill canonicalization table ────────────────────────────────────────────

_SKILL_ALIASES: dict[str, str] = {
    "ml": "Machine Learning",
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "dl": "Deep Learning",
    "nlp": "Natural Language Processing",
    "natural language processing": "Natural Language Processing",
    "python3": "Python",
    "python 3": "Python",
    "py": "Python",
    "python": "Python",
    "js": "JavaScript",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "sql": "SQL",
    "mysql": "MySQL",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "aws": "AWS",
    "amazon web services": "AWS",
    "gcp": "GCP",
    "google cloud": "GCP",
    "azure": "Azure",
    "docker": "Docker",
    "k8s": "Kubernetes",
    "kubernetes": "Kubernetes",
    "tensorflow": "TensorFlow",
    "tf": "TensorFlow",
    "pytorch": "PyTorch",
    "torch": "PyTorch",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scikit-learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "git": "Git",
    "github": "GitHub",
    "ci/cd": "CI/CD",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "rest apis": "REST APIs",
    "graphql": "GraphQL",
    "java": "Java",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "csharp": "C#",
    "go": "Go",
    "golang": "Go",
    "rust": "Rust",
    "ruby": "Ruby",
    "r": "R",
    "scala": "Scala",
    "spark": "Apache Spark",
    "apache spark": "Apache Spark",
    "hadoop": "Hadoop",
    "kafka": "Kafka",
    "airflow": "Apache Airflow",
    "apache airflow": "Apache Airflow",
    "flask": "Flask",
    "django": "Django",
    "fastapi": "FastAPI",
    "html": "HTML",
    "css": "CSS",
    "linux": "Linux",
    "bash": "Bash",
    "shell scripting": "Bash",
    "data analysis": "Data Analysis",
    "data science": "Data Science",
    "data engineering": "Data Engineering",
    "etl": "ETL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "elasticsearch": "Elasticsearch",
    "tableau": "Tableau",
    "power bi": "Power BI",
}

# Canonical skill names for fuzzy matching fallback.
_CANONICAL_SKILLS: list[str] = sorted(set(_SKILL_ALIASES.values()))

_FUZZY_THRESHOLD = 85  # Minimum similarity score for fuzzy matching.


# ── Public API ──────────────────────────────────────────────────────────────

def normalize_phone(raw: str | None, default_region: str = "IN") -> str | None:
    """Normalize a phone number to E.164 format.

    Args:
        raw: Raw phone string (e.g. ``"9876543210"``).
        default_region: ISO-3166 Alpha-2 region for numbers without country code.

    Returns:
        E.164 string (e.g. ``"+919876543210"``) or ``None`` on failure.
    """
    if not raw:
        return None

    try:
        parsed = phonenumbers.parse(raw, default_region)
        if phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        logger.warning("Invalid phone number: %s", raw)
        return None
    except phonenumbers.NumberParseException as exc:
        logger.warning("Phone parse error for '%s': %s", raw, exc)
        return None


def normalize_date(raw: str | None) -> str | None:
    """Normalize a date string to ``YYYY-MM`` format.

    Handles ``"Jan 2023"``, ``"January 2023"``, ``"01/2023"``, ``"2023-01"``, etc.

    Returns:
        Normalized date string or ``None`` on failure.
    """
    if not raw:
        return None

    cleaned = raw.strip()

    # Handle MM/YYYY pattern directly.
    mm_yyyy = re.match(r"^(\d{1,2})/(\d{4})$", cleaned)
    if mm_yyyy:
        month, year = int(mm_yyyy.group(1)), mm_yyyy.group(2)
        if 1 <= month <= 12:
            return f"{year}-{month:02d}"
        return None

    # Handle bare year.
    if re.match(r"^\d{4}$", cleaned):
        return f"{cleaned}-01"

    try:
        dt = dateutil_parser.parse(cleaned, fuzzy=True)
        return dt.strftime("%Y-%m")
    except (ValueError, OverflowError):
        logger.warning("Date parse error for '%s'", raw)
        return None


def normalize_skill(raw: str) -> str:
    """Canonicalize a single skill string.

    1. Exact alias lookup (case-insensitive).
    2. Fuzzy match against canonical skill names.
    3. Title-case fallback.

    Returns:
        Canonical skill name.
    """
    key = raw.strip().lower()
    if not key:
        return raw.strip()

    # Step 1 — exact alias.
    if key in _SKILL_ALIASES:
        return _SKILL_ALIASES[key]

    # Step 2 — fuzzy match.
    best_score = 0.0
    best_match = ""
    for canonical in _CANONICAL_SKILLS:
        score = fuzz.ratio(key, canonical.lower())
        if score > best_score:
            best_score = score
            best_match = canonical
    if best_score >= _FUZZY_THRESHOLD:
        return best_match

    # Step 3 — title-case fallback.
    return raw.strip().title()


def normalize_skills(raw_skills: list[str]) -> list[str]:
    """Normalize and deduplicate a list of skills.

    Returns:
        Ordered list of unique canonical skill names.
    """
    seen: set[str] = set()
    result: list[str] = []
    for skill in raw_skills:
        canonical = normalize_skill(skill)
        if canonical.lower() not in seen:
            seen.add(canonical.lower())
            result.append(canonical)
    return result


def normalize_country(raw: str | None) -> str | None:
    """Convert a country name to ISO-3166 Alpha-2 code.

    Args:
        raw: Country name or code (e.g. ``"United States"``, ``"India"``).

    Returns:
        Alpha-2 code (e.g. ``"US"``, ``"IN"``) or ``None``.
    """
    if not raw:
        return None

    cleaned = raw.strip()

    # Already an Alpha-2 code?
    if len(cleaned) == 2 and cleaned.upper().isalpha():
        try:
            pycountry.countries.get(alpha_2=cleaned.upper())
            return cleaned.upper()
        except Exception:
            pass

    # Lookup by name.
    try:
        country = pycountry.countries.lookup(cleaned)
        return country.alpha_2
    except LookupError:
        pass

    # Fuzzy search.
    try:
        results = pycountry.countries.search_fuzzy(cleaned)
        if results:
            return results[0].alpha_2
    except LookupError:
        pass

    logger.warning("Could not resolve country: '%s'", raw)
    return None


def normalize_email(raw: str | None) -> str | None:
    """Normalize an email: lowercase, strip whitespace.

    Returns:
        Normalized email or ``None``.
    """
    if not raw:
        return None
    return raw.strip().lower()


def normalize_emails(raw_emails: list[str | None]) -> list[str]:
    """Normalize and deduplicate a list of emails."""
    seen: set[str] = set()
    result: list[str] = []
    for email in raw_emails:
        normed = normalize_email(email)
        if normed and normed not in seen:
            seen.add(normed)
            result.append(normed)
    return result


def normalize_phones(raw_phones: list[str | None], default_region: str = "IN") -> list[str]:
    """Normalize and deduplicate a list of phone numbers."""
    seen: set[str] = set()
    result: list[str] = []
    for phone in raw_phones:
        normed = normalize_phone(phone, default_region)
        if normed and normed not in seen:
            seen.add(normed)
            result.append(normed)
    return result


def normalize_dates_in_entries(
    entries: list[dict[str, Any]],
    date_key: str = "dates",
) -> list[dict[str, Any]]:
    """Normalize date fields within a list of entry dicts (education/experience).

    Modifies in-place and returns the list.
    """
    for entry in entries:
        raw = entry.get(date_key)
        if raw and isinstance(raw, str):
            # Handle range strings like "Jan 2020 – Dec 2022".
            parts = re.split(r"\s*[–—-]\s*", raw)
            normalized_parts = [normalize_date(p) for p in parts]
            entry[date_key] = " – ".join(p for p in normalized_parts if p) or None
    return entries
