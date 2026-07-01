"""
test_merge.py — Unit tests for the merge module.
"""

import pytest
from transformer.merge import (
    generate_candidate_id,
    match_candidates,
    merge_records,
)


class TestGenerateCandidateId:
    """Tests for deterministic candidate ID generation."""

    def test_deterministic(self) -> None:
        id1 = generate_candidate_id("test@email.com", "John Doe")
        id2 = generate_candidate_id("test@email.com", "John Doe")
        assert id1 == id2

    def test_different_inputs(self) -> None:
        id1 = generate_candidate_id("a@b.com", "Name")
        id2 = generate_candidate_id("x@y.com", "Other")
        assert id1 != id2

    def test_case_insensitive(self) -> None:
        id1 = generate_candidate_id("TEST@email.com", "John")
        id2 = generate_candidate_id("test@email.com", "john")
        assert id1 == id2

    def test_length(self) -> None:
        cid = generate_candidate_id("test@test.com")
        assert len(cid) == 12


class TestMatchCandidates:
    """Tests for candidate matching logic."""

    def test_match_by_email(self) -> None:
        csv = {"name": "Alice", "email": "alice@test.com", "phone": "1234"}
        resume = {"name": "Alice B", "email": "alice@test.com", "phone": "5678"}
        assert match_candidates(csv, resume) is True

    def test_match_by_email_case_insensitive(self) -> None:
        csv = {"name": "Bob", "email": "Bob@Test.COM", "phone": "1234"}
        resume = {"name": "Robert", "email": "bob@test.com", "phone": "1234"}
        assert match_candidates(csv, resume) is True

    def test_no_match(self) -> None:
        csv = {"name": "Alice", "email": "alice@a.com", "phone": "1111"}
        resume = {"name": "Bob", "email": "bob@b.com", "phone": "2222"}
        assert match_candidates(csv, resume) is False

    def test_match_by_name_and_phone(self) -> None:
        csv = {"name": "Alice Johnson", "email": None, "phone": "9876543210"}
        resume = {"name": "Alice Johnson", "email": None, "phone": "+919876543210"}
        # Digits match: 9876543210 == 919876543210 — no exact digit match.
        # This should NOT match because digits don't exactly match.
        assert match_candidates(csv, resume) is False

    def test_none_inputs(self) -> None:
        assert match_candidates(None, None) is False
        assert match_candidates({"name": "A"}, None) is False
        assert match_candidates(None, {"name": "B"}) is False


class TestMergeRecords:
    """Tests for record merging."""

    def test_csv_priority(self) -> None:
        csv = {"name": "Alice Smith", "email": "a@b.com", "phone": "9876543210",
               "current_company": "Google", "title": "Engineer"}
        resume = {"name": "Alice", "email": "a@b.com", "phone": "9876543210",
                  "skills": ["Python", "ML"], "education": [], "experience": []}
        result = merge_records(csv, resume)
        # CSV name should win.
        assert result["full_name"] == "Alice Smith"

    def test_skills_from_resume(self) -> None:
        csv = {"name": "Bob", "email": "b@c.com", "phone": None,
               "current_company": None, "title": None}
        resume = {"name": "Bob", "email": "b@c.com", "phone": None,
                  "skills": ["Python", "ML"], "education": [], "experience": []}
        result = merge_records(csv, resume)
        assert "Python" in result["skills"]
        assert "Machine Learning" in result["skills"]

    def test_email_dedup(self) -> None:
        csv = {"name": "C", "email": "same@email.com", "phone": None,
               "current_company": None, "title": None}
        resume = {"name": "C", "email": "SAME@EMAIL.COM", "phone": None,
                  "skills": [], "education": [], "experience": []}
        result = merge_records(csv, resume)
        assert len(result["emails"]) == 1

    def test_resume_only(self) -> None:
        resume = {"name": "Solo", "email": "solo@test.com", "phone": "1234567890",
                  "skills": ["Go"], "education": [], "experience": []}
        result = merge_records(None, resume)
        assert result["full_name"] == "Solo"
        assert "solo@test.com" in result["emails"]

    def test_csv_only(self) -> None:
        csv = {"name": "CSV Only", "email": "csv@test.com", "phone": "9876543210",
               "current_company": "Acme", "title": "Dev"}
        result = merge_records(csv, None)
        assert result["full_name"] == "CSV Only"
        assert "csv@test.com" in result["emails"]

    def test_headline_construction(self) -> None:
        csv = {"name": "X", "email": "x@y.com", "phone": None,
               "current_company": "Google", "title": "Engineer"}
        result = merge_records(csv, None)
        assert "Engineer at Google" in result["headline"]

    def test_candidate_id_present(self) -> None:
        csv = {"name": "Test", "email": "t@t.com", "phone": None,
               "current_company": None, "title": None}
        result = merge_records(csv, None)
        assert result["candidate_id"] is not None
        assert len(result["candidate_id"]) == 12


class TestDuplicateCandidate:
    """Edge case: merging a duplicate candidate (same person from both sources)."""

    def test_duplicate_merge(self) -> None:
        csv = {
            "name": "Riya Bhatt",
            "email": "riya.bhatt@email.com",
            "phone": "9876543210",
            "current_company": "Google",
            "title": "Senior Software Engineer",
        }
        resume = {
            "name": "Riya Bhatt",
            "email": "riya.bhatt@email.com",
            "phone": "+919876543210",
            "skills": ["Python", "ML", "Docker"],
            "education": [{"institution": "IIT Delhi", "degree": "B.Tech", "dates": "2014 – 2018"}],
            "experience": [
                {"description": "Engineer at Microsoft | Jan 2021 – Present", "dates": "2021 – 2026"},
            ],
        }
        result = merge_records(csv, resume)
        # CSV name wins.
        assert result["full_name"] == "Riya Bhatt"
        # Email should be deduped.
        assert len(result["emails"]) == 1
        # Skills are from resume, normalized.
        assert "Python" in result["skills"]
        assert "Machine Learning" in result["skills"]
        # Headline includes CSV title + company.
        assert "Google" in result["headline"]
