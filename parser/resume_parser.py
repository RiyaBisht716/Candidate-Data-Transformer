"""
resume_parser.py — Unstructured source parser for .docx resume files.

Extracts candidate information (name, email, phone, skills, education,
experience) from a Word document using regex-based heuristics.
"""

import logging
import re
from pathlib import Path
from typing import Any

from docx import Document

logger = logging.getLogger(__name__)

# ── Regex patterns ──────────────────────────────────────────────────────────

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,5}[-.\s]?\d{3,5}"
)

# Common section headings (case-insensitive).
_SECTION_RE = re.compile(
    r"^(skills?|technical\s+skills?|education|experience|work\s+experience"
    r"|professional\s+experience|summary|objective|profile|projects?)\s*:?\s*$",
    re.IGNORECASE,
)

# Date pattern covering "Jan 2023", "January 2023", "01/2023", "2023-01", "2023".
_DATE_RE = re.compile(
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?"
    r"|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?"
    r"|Dec(?:ember)?)\s+\d{4}"
    r"|\d{1,2}/\d{4}"
    r"|\d{4}-\d{2}"
    r"|\d{4}",
    re.IGNORECASE,
)

# Skills delimiters (comma, pipe, semicolon, bullet-like patterns).
_SKILL_DELIM_RE = re.compile(r"[,;|•·●■►▸–—-]\s*|\n")


def parse_resume(file_path: str | Path) -> dict[str, Any]:
    """Parse a .docx resume and extract candidate fields.

    Args:
        file_path: Path to the ``.docx`` file.

    Returns:
        Dictionary with keys:
        ``name``, ``email``, ``phone``, ``skills``, ``education``,
        ``experience``.  Values may be ``None`` or empty lists if
        extraction fails.

    Raises:
        FileNotFoundError: If *file_path* does not exist.
    """
    path = Path(file_path)
    if not path.exists():
        logger.error("Resume file not found: %s", path)
        raise FileNotFoundError(f"Resume file not found: {path}")

    logger.info("Parsing resume: %s", path)

    try:
        doc = Document(str(path))
    except Exception as exc:
        logger.error("Failed to open DOCX file %s: %s", path, exc)
        return _empty_result()

    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    if not paragraphs:
        logger.warning("Resume appears empty: %s", path)
        return _empty_result()

    # Partition text into sections.
    sections = _split_sections(paragraphs)
    full_text = "\n".join(paragraphs)

    result: dict[str, Any] = {
        "name": _extract_name(paragraphs),
        "email": _extract_email(full_text),
        "phone": _extract_phone(full_text),
        "skills": _extract_skills(sections),
        "education": _extract_education(sections),
        "experience": _extract_experience(sections),
    }

    logger.info("Resume parsed — extracted %d non-empty fields.", sum(1 for v in result.values() if v))
    return result


# ── Internal helpers ────────────────────────────────────────────────────────

def _empty_result() -> dict[str, Any]:
    """Return a blank extraction result."""
    return {
        "name": None,
        "email": None,
        "phone": None,
        "skills": [],
        "education": [],
        "experience": [],
    }


def _split_sections(paragraphs: list[str]) -> dict[str, list[str]]:
    """Split paragraphs into named sections using heading detection."""
    sections: dict[str, list[str]] = {}
    current: str | None = None

    for para in paragraphs:
        match = _SECTION_RE.match(para)
        if match:
            current = match.group(1).lower().strip()
            # Normalize common synonyms.
            if "experience" in current:
                current = "experience"
            if "skill" in current:
                current = "skills"
            sections.setdefault(current, [])
        elif current:
            sections[current].append(para)

    return sections


def _extract_name(paragraphs: list[str]) -> str | None:
    """Heuristic: the first non-email, non-phone paragraph is the name."""
    for para in paragraphs[:5]:
        if _EMAIL_RE.search(para) or _PHONE_RE.search(para):
            continue
        if _SECTION_RE.match(para):
            continue
        # Likely a name if it's short and mostly alphabetic.
        cleaned = para.strip()
        if 2 <= len(cleaned) <= 60 and re.match(r"^[A-Za-z\s.\-']+$", cleaned):
            return cleaned
    return None


def _extract_email(text: str) -> str | None:
    """Return the first email address found."""
    match = _EMAIL_RE.search(text)
    return match.group(0).strip() if match else None


def _extract_phone(text: str) -> str | None:
    """Return the first phone number found."""
    match = _PHONE_RE.search(text)
    if match:
        raw = match.group(0).strip()
        # Strip non-digit except leading +.
        digits = re.sub(r"[^\d+]", "", raw)
        return digits if digits else None
    return None


def _extract_skills(sections: dict[str, list[str]]) -> list[str]:
    """Extract skills from the 'skills' section."""
    lines = sections.get("skills", [])
    if not lines:
        return []

    raw_text = " ".join(lines)
    tokens = _SKILL_DELIM_RE.split(raw_text)
    skills = [t.strip() for t in tokens if t.strip() and len(t.strip()) > 1]
    return skills


def _extract_education(sections: dict[str, list[str]]) -> list[dict[str, str | None]]:
    """Extract education entries from the 'education' section."""
    lines = sections.get("education", [])
    entries: list[dict[str, str | None]] = []

    for line in lines:
        dates = _DATE_RE.findall(line)
        entry: dict[str, str | None] = {
            "institution": _clean_institution(line, dates),
            "degree": _extract_degree(line),
            "dates": " – ".join(dates) if dates else None,
        }
        # Only keep entries with meaningful content.
        if entry["institution"] or entry["degree"]:
            entries.append(entry)

    return entries


def _extract_experience(sections: dict[str, list[str]]) -> list[dict[str, str | None]]:
    """Extract work-experience entries from the 'experience' section."""
    lines = sections.get("experience", [])
    entries: list[dict[str, str | None]] = []

    for line in lines:
        dates = _DATE_RE.findall(line)
        entry: dict[str, str | None] = {
            "description": line,
            "dates": " – ".join(dates) if dates else None,
        }
        entries.append(entry)

    return entries


def _clean_institution(line: str, dates: list[str]) -> str:
    """Remove dates from a line to isolate the institution name."""
    cleaned = line
    for d in dates:
        cleaned = cleaned.replace(d, "")
    # Remove common separators left behind.
    cleaned = re.sub(r"[|,;–—-]+\s*$", "", cleaned).strip()
    return cleaned if cleaned else line


def _extract_degree(line: str) -> str | None:
    """Attempt to detect a degree from a line."""
    degree_re = re.compile(
        r"(B\.?(?:Tech|Sc|A|E|Com)|M\.?(?:Tech|Sc|A|E|Com|BA)"
        r"|Ph\.?D|MBA|Bachelor|Master|Diploma|Associate)[^\n,;]*",
        re.IGNORECASE,
    )
    match = degree_re.search(line)
    return match.group(0).strip() if match else None
