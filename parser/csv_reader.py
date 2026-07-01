"""
csv_reader.py — Structured source reader for recruiter CSV files.

Reads a CSV file containing candidate records exported by recruiters
and returns a list of dictionaries with standardized field names.
"""

import logging
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


# Mapping from possible CSV column headers to internal canonical keys.
_COLUMN_MAP: dict[str, str] = {
    "name": "name",
    "full_name": "name",
    "candidate_name": "name",
    "email": "email",
    "email_address": "email",
    "phone": "phone",
    "phone_number": "phone",
    "mobile": "phone",
    "current_company": "current_company",
    "company": "current_company",
    "title": "title",
    "job_title": "title",
    "designation": "title",
}


def read_csv(file_path: str | Path) -> list[dict[str, Any]]:
    """Read a recruiter CSV file and return a list of candidate dicts.

    Args:
        file_path: Path to the CSV file.

    Returns:
        List of dictionaries, one per candidate row.  Each dict uses
        the internal canonical keys (name, email, phone, current_company,
        title).  Missing values are represented as ``None``.

    Raises:
        FileNotFoundError: If *file_path* does not exist.
    """
    path = Path(file_path)
    if not path.exists():
        logger.error("CSV file not found: %s", path)
        raise FileNotFoundError(f"CSV file not found: {path}")

    logger.info("Reading CSV file: %s", path)

    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    except Exception as exc:
        logger.error("Failed to parse CSV file %s: %s", path, exc)
        return []

    # Normalize column names to lowercase and strip whitespace.
    df.columns = [col.strip().lower() for col in df.columns]

    # Rename columns using the mapping; keep unmapped columns as-is.
    df = df.rename(columns={k: v for k, v in _COLUMN_MAP.items() if k in df.columns})

    records: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        record: dict[str, Any] = {}
        for field in ("name", "email", "phone", "current_company", "title"):
            value = row.get(field, "")
            record[field] = value.strip() if isinstance(value, str) and value.strip() else None
        records.append(record)

    logger.info("Parsed %d candidate(s) from CSV.", len(records))
    return records
