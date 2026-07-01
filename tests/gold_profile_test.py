"""
gold_profile_test.py — End-to-end golden profile test.

Verifies that the full pipeline produces an expected output given
known inputs.  This is an integration test that exercises the entire
pipeline path without hitting the filesystem for .docx files.
"""

import pytest
from typing import Any

from transformer.merge import merge_records
from transformer.confidence import score_candidate
from transformer.provenance import build_provenance
from transformer.projection import project
from validator import validate_output


def _sample_csv() -> dict[str, Any]:
    """Return a representative CSV record."""
    return {
        "name": "Riya Bhatt",
        "email": "riya.bhatt@email.com",
        "phone": "9876543210",
        "current_company": "Google",
        "title": "Senior Software Engineer",
    }


def _sample_resume() -> dict[str, Any]:
    """Return a representative resume record."""
    return {
        "name": "Riya Bhatt",
        "email": "riya.bhatt@email.com",
        "phone": "+919876543210",
        "skills": ["Python", "ML", "Docker", "AWS", "TensorFlow"],
        "education": [
            {"institution": "IIT Delhi", "degree": "B.Tech in Computer Science", "dates": "2014 – 2018"},
        ],
        "experience": [
            {"description": "Senior Engineer at Microsoft | Jan 2021 – Present", "dates": "Jan 2021 – Dec 2025"},
            {"description": "Software Engineer at Infosys | Jun 2018 – Dec 2020", "dates": "Jun 2018 – Dec 2020"},
        ],
    }


def _default_config() -> dict[str, Any]:
    """Return the default configuration."""
    return {
        "fields": [
            {"path": "candidate_id"},
            {"path": "full_name"},
            {"path": "emails"},
            {"path": "phones"},
            {"path": "location"},
            {"path": "links"},
            {"path": "headline"},
            {"path": "years_experience"},
            {"path": "skills"},
            {"path": "experience"},
            {"path": "education"},
            {"path": "provenance"},
            {"path": "overall_confidence"},
        ],
        "include_confidence": True,
        "include_provenance": True,
        "on_missing": "null",
    }


class TestGoldProfile:
    """End-to-end golden profile tests."""

    def test_full_pipeline(self) -> None:
        csv = _sample_csv()
        resume = _sample_resume()

        # Step 1: Merge.
        canonical = merge_records(csv, resume)

        # Step 2: Confidence.
        scores = score_candidate(csv, resume)
        canonical["overall_confidence"] = scores["overall_confidence"]

        # Step 3: Provenance.
        prov = build_provenance(csv, resume)
        canonical["provenance"] = prov

        # Step 4: Validate canonical.
        errors = validate_output(canonical)
        assert len(errors) == 0, f"Validation errors: {errors}"

        # Step 5: Project.
        config = _default_config()
        projected = project(canonical, config, scores, prov)

        # Assertions on projected output.
        assert projected["full_name"] == "Riya Bhatt"
        assert "riya.bhatt@email.com" in projected["emails"]
        assert len(projected["emails"]) == 1  # Deduped.
        assert "Python" in projected["skills"]
        assert "Machine Learning" in projected["skills"]
        assert projected["candidate_id"] is not None
        assert projected["overall_confidence"] > 0.0

    def test_determinism(self) -> None:
        """Same inputs must produce same outputs."""
        csv = _sample_csv()
        resume = _sample_resume()

        canonical1 = merge_records(csv, resume)
        canonical2 = merge_records(csv, resume)

        assert canonical1 == canonical2

        scores1 = score_candidate(csv, resume)
        scores2 = score_candidate(csv, resume)
        assert scores1 == scores2

    def test_custom_projection(self) -> None:
        """Test projection with field renaming and subset selection."""
        csv = _sample_csv()
        resume = _sample_resume()

        canonical = merge_records(csv, resume)
        scores = score_candidate(csv, resume)
        prov = build_provenance(csv, resume)
        canonical["overall_confidence"] = scores["overall_confidence"]
        canonical["provenance"] = prov

        custom_config: dict[str, Any] = {
            "fields": [
                {"path": "full_name"},
                {"path": "primary_email", "from": "emails[0]"},
                {"path": "skills"},
            ],
            "include_confidence": False,
            "include_provenance": False,
            "on_missing": "omit",
        }

        projected = project(canonical, custom_config, scores, prov)

        assert "full_name" in projected
        assert "primary_email" in projected
        assert projected["primary_email"] == "riya.bhatt@email.com"
        assert "skills" in projected
        # Confidence and provenance should NOT be in output.
        assert "overall_confidence" not in projected
        assert "provenance" not in projected

    def test_conflict_confidence(self) -> None:
        """CSV company=Google, Resume experience=Microsoft → conflict score."""
        csv = _sample_csv()  # company=Google
        resume = _sample_resume()  # experience mentions Microsoft

        scores = score_candidate(csv, resume)

        # full_name: both have same → 0.90.
        assert scores["full_name"] == 0.90
        # emails: both same → 0.90.
        assert scores["emails"] == 0.90
        # skills: resume only → 0.60.
        assert scores["skills"] == 0.60
        # overall > 0.
        assert scores["overall_confidence"] > 0.0
