# Multi-Source Candidate Data Transformer

> Production-quality Python pipeline that ingests candidate information from multiple heterogeneous data sources and generates ONE canonical, normalized JSON profile.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Tests](https://img.shields.io/badge/Tests-pytest-blue)

---

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Pipeline Diagram](#pipeline-diagram)
- [Folder Structure](#folder-structure)
- [Features](#features)
- [Normalization Rules](#normalization-rules)
- [Merge Policy](#merge-policy)
- [Confidence Policy](#confidence-policy)
- [Provenance](#provenance)
- [Runtime Configuration](#runtime-configuration)
- [Requirements](#requirements)
- [Installation](#installation)
- [Run Commands](#run-commands)
- [Example Input](#example-input)
- [Example Output](#example-output)
- [Testing](#testing)
- [CLI Usage](#cli-usage)
- [Future Improvements](#future-improvements)
- [Screenshots](#screenshots)
- [License](#license)
- [Author](#author)

---

## Project Overview

The **Multi-Source Candidate Data Transformer** is a modular, deterministic Python pipeline designed to:

1. **Read** candidate data from multiple heterogeneous sources (recruiter CSV + resume DOCX)
2. **Extract** structured fields from unstructured documents
3. **Normalize** phone numbers, dates, skills, countries, and emails
4. **Merge** records from different sources with conflict resolution
5. **Score** confidence per field and overall
6. **Track** provenance (which field came from which source and method)
7. **Project** the canonical record into any requested output schema
8. **Validate** the final output against type and format rules

The pipeline is **deterministic** — same input always produces the same output.

---

## Architecture

The project follows **clean architecture** and **SOLID principles**:

- **Single Responsibility**: Each module handles one concern (parsing, normalization, merging, etc.)
- **Open/Closed**: New sources can be added without modifying existing parsers
- **Dependency Inversion**: Pipeline stages depend on abstractions, not concrete implementations
- **Separation of Concerns**: Canonical record is never modified by the projection layer

```
┌─────────────────────────────────────────────────────────┐
│                    CLI (cli.py)                          │
├─────────────────────────────────────────────────────────┤
│                 Pipeline (main.py)                       │
├──────────┬──────────┬───────────┬───────────┬───────────┤
│  Parser  │Transform │Confidence │Provenance │Projection │
│  Layer   │  Layer   │  Scoring  │ Tracking  │  Layer    │
├──────────┴──────────┴───────────┴───────────┴───────────┤
│              Validator (validator.py)                     │
└─────────────────────────────────────────────────────────┘
```

---

## Pipeline Diagram

```
Input (CSV + DOCX)
       │
       ▼
   ┌────────┐
   │ Reader │  ← csv_reader.py / resume_parser.py
   └───┬────┘
       ▼
   ┌────────┐
   │ Parser │  ← Extract raw fields
   └───┬────┘
       ▼
   ┌────────────┐
   │ Extraction │  ← Regex + pandas
   └───┬────────┘
       ▼
   ┌──────────────┐
   │Normalization │  ← normalize.py (phone, date, skill, country, email)
   └───┬──────────┘
       ▼
   ┌────────┐
   │ Merge  │  ← merge.py (email match → name+phone fallback)
   └───┬────┘
       ▼
   ┌───────────────────┐
   │Conflict Resolution│  ← Structured wins; confidence reduced on conflict
   └───┬───────────────┘
       ▼
   ┌────────────────────┐
   │Confidence Scoring  │  ← confidence.py (CSV=0.90, Resume=0.60, Conflict=0.75)
   └───┬────────────────┘
       ▼
   ┌────────────────────┐
   │Provenance Tracking │  ← provenance.py (field/source/method)
   └───┬────────────────┘
       ▼
   ┌──────────────────┐
   │ Projection Layer │  ← projection.py (field selection, renaming, config)
   └───┬──────────────┘
       ▼
   ┌────────────┐
   │ Validation │  ← validator.py (types, formats, required fields)
   └───┬────────┘
       ▼
   Output JSON
```

---

## Folder Structure

```
candidate-transformer/
│
├── input/
│   ├── recruiter.csv            # Sample recruiter CSV
│   └── resume.docx              # Sample resume (generated via generate_resume.py)
│
├── config/
│   ├── default_config.json      # Full canonical output config
│   └── custom_config.json       # Custom projected output config
│
├── output/                      # Generated output files
│   ├── default_output.json
│   └── custom_output.json
│
├── parser/
│   ├── __init__.py
│   ├── csv_reader.py            # Recruiter CSV reader
│   └── resume_parser.py         # Resume DOCX parser (regex-based)
│
├── transformer/
│   ├── __init__.py
│   ├── normalize.py             # Phone, date, skill, country, email normalization
│   ├── merge.py                 # Record matching and merging
│   ├── confidence.py            # Confidence scoring
│   ├── provenance.py            # Provenance tracking
│   └── projection.py            # Output projection layer
│
├── tests/
│   ├── __init__.py
│   ├── test_normalize.py        # Normalization unit tests
│   ├── test_merge.py            # Merge + conflict resolution tests
│   └── gold_profile_test.py     # End-to-end integration test
│
├── validator.py                 # Output validation
├── cli.py                       # Command-line interface
├── main.py                      # Pipeline entry point
├── generate_resume.py           # Helper to generate sample resume.docx
├── requirements.txt             # Python dependencies
├── sample_outputs/              # Reference output examples
│   ├── default_output.json
│   └── custom_output.json
└── README.md                    # This file
```

---

## Features

| Feature | Description |
|---------|-------------|
| **Multi-source ingestion** | CSV (structured) + DOCX resume (unstructured) |
| **Deterministic pipeline** | Same input → same output, always |
| **E.164 phone normalization** | `9876543210` → `+919876543210` |
| **Skill canonicalization** | `ML` → `Machine Learning`, fuzzy matching |
| **ISO-3166 country codes** | `United States` → `US` |
| **Date normalization** | `Jan 2023` / `01/2023` → `2023-01` |
| **Email normalization** | Lowercase, trim, dedup |
| **Conflict resolution** | Structured source wins |
| **Confidence scoring** | CSV=0.90, Resume=0.60, Conflict=0.75 |
| **Provenance tracking** | Field → source → method |
| **Runtime configuration** | JSON config for field selection, renaming, policies |
| **Projection layer** | Canonical record → custom output without mutation |
| **Output validation** | Types, formats, required fields |
| **Robust error handling** | Never crashes, returns warnings |

---

## Normalization Rules

| Field | Input | Output |
|-------|-------|--------|
| **Phone** | `9876543210` | `+919876543210` |
| **Date** | `Jan 2023` / `January 2023` / `01/2023` | `2023-01` |
| **Skill** | `ML` / `machine learning` | `Machine Learning` |
| **Skill** | `Python3` | `Python` |
| **Country** | `United States` | `US` |
| **Country** | `India` | `IN` |
| **Email** | `User@Email.COM ` | `user@email.com` |

---

## Merge Policy

| Aspect | Rule |
|--------|------|
| **Primary match key** | Email (case-insensitive) |
| **Fallback match key** | Name (fuzzy ≥ 85%) + Phone (digit match) |
| **Priority** | CSV > Resume |
| **Conflict resolution** | Structured source (CSV) wins |
| **Duplicates** | Emails, phones, and skills are deduplicated |

---

## Confidence Policy

| Source | Confidence |
|--------|------------|
| CSV field | `0.90` |
| Resume field | `0.60` |
| Conflict (both sources, different values) | `0.75` |
| Agreement (both sources, same value) | `0.90` |
| **Overall** | Mean of non-zero field confidences |

### Conflict Example

```
CSV company:    Google
Resume company: Microsoft
→ Structured wins → Confidence: 0.75
```

---

## Provenance

Every extracted field stores its origin:

```json
{
  "field": "skills",
  "source": "resume",
  "method": "regex"
}
```

| Key | Description |
|-----|-------------|
| `field` | Canonical field name |
| `source` | `"csv"` or `"resume"` |
| `method` | `"pandas_csv"` or `"regex"` |

---

## Runtime Configuration

The pipeline supports a JSON configuration file that controls:

| Setting | Description |
|---------|-------------|
| `fields` | Which fields to include and optional renaming |
| `include_confidence` | Enable/disable confidence in output |
| `include_provenance` | Enable/disable provenance in output |
| `on_missing` | `"null"` / `"omit"` / `"error"` |

### Default Config

```json
{
  "fields": [
    {"path": "candidate_id"},
    {"path": "full_name"},
    {"path": "emails"},
    {"path": "phones"},
    {"path": "skills"},
    {"path": "experience"},
    {"path": "education"}
  ],
  "include_confidence": true,
  "include_provenance": true,
  "on_missing": "null"
}
```

### Custom Config (with field renaming)

```json
{
  "fields": [
    {"path": "full_name"},
    {"path": "primary_email", "from": "emails[0]"},
    {"path": "primary_phone", "from": "phones[0]"},
    {"path": "skills"}
  ],
  "include_confidence": true,
  "include_provenance": false,
  "on_missing": "omit"
}
```

---

## Requirements

- Python 3.11+
- pandas
- python-docx
- phonenumbers
- python-dateutil
- pycountry
- jsonschema
- rapidfuzz
- pytest

---

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd candidate-transformer

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/macOS)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Generate sample resume (one-time)
python generate_resume.py
```

---

## Run Commands

### Default Config (full output)

```bash
python main.py --csv input/recruiter.csv --resume input/resume.docx --config config/default_config.json
```

Generates: `output/default_output.json`

### Custom Config (projected output)

```bash
python main.py --csv input/recruiter.csv --resume input/resume.docx --config config/custom_config.json
```

Generates: `output/custom_output.json`

### With custom output path

```bash
python main.py --csv input/recruiter.csv --resume input/resume.docx --config config/default_config.json --output my_output.json
```

### With debug logging

```bash
python main.py --csv input/recruiter.csv --resume input/resume.docx --config config/default_config.json --log-level DEBUG
```

---

## Example Input

### Recruiter CSV (`input/recruiter.csv`)

```csv
name,email,phone,current_company,title
Riya Bhatt,riya.bhatt@email.com,9876543210,Google,Senior Software Engineer
Amit Sharma,amit.sharma@techcorp.in,8765432109,Microsoft,Data Engineer
```

### Resume (`input/resume.docx`)

A Word document containing:
- Name: Riya Bhatt
- Email: riya.bhatt@email.com
- Phone: +91-9876543210
- Skills: Python, Java, ML, Docker, AWS, etc.
- Experience: 2 positions (Microsoft, Infosys)
- Education: B.Tech, IIT Delhi

---

## Example Output

### Default Output (all fields)

```json
{
  "candidate_id": "7a3b2c1d4e5f",
  "full_name": "Riya Bhatt",
  "emails": ["riya.bhatt@email.com"],
  "phones": ["+919876543210"],
  "headline": "Senior Software Engineer at Google",
  "skills": ["Python", "Machine Learning", "Docker", "AWS"],
  "overall_confidence": 0.7714,
  "provenance": [
    {"field": "skills", "source": "resume", "method": "regex"},
    {"field": "full_name", "source": "csv", "method": "pandas_csv"}
  ]
}
```

### Custom Output (projected)

```json
{
  "full_name": "Riya Bhatt",
  "primary_email": "riya.bhatt@email.com",
  "primary_phone": "+919876543210",
  "skills": ["Python", "Machine Learning", "Docker"],
  "overall_confidence": 0.7714
}
```

---

## Testing

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_normalize.py

# Run specific test class
pytest tests/test_merge.py::TestMergeRecords

# Run with coverage (requires pytest-cov)
pytest --cov=. --cov-report=term-missing
```

### Test Coverage

| Module | Tests |
|--------|-------|
| `test_normalize.py` | Phone, date, skill, country, email normalization |
| `test_merge.py` | Candidate matching, merging, conflict resolution, dedup |
| `gold_profile_test.py` | End-to-end pipeline, determinism, custom projection, confidence |

---

## CLI Usage

```
usage: candidate-transformer [-h] --csv CSV --resume RESUME --config CONFIG
                              [--output OUTPUT] [--log-level {DEBUG,INFO,WARNING,ERROR}]

Multi-Source Candidate Data Transformer

required arguments:
  --csv CSV          Path to the recruiter CSV file
  --resume RESUME    Path to the resume .docx file
  --config CONFIG    Path to the runtime configuration JSON file

optional arguments:
  --output OUTPUT    Path to the output JSON file
  --log-level LEVEL  Logging verbosity (default: INFO)
```

---

## Future Improvements

- [ ] **Additional sources**: LinkedIn API, GitHub profile parser, JSON resume
- [ ] **ML-based extraction**: Replace regex with NER models for resume parsing
- [ ] **Web UI**: Flask/FastAPI dashboard for visual pipeline monitoring
- [ ] **Batch processing**: Process multiple candidates in parallel
- [ ] **Database storage**: PostgreSQL/MongoDB backend for candidate profiles
- [ ] **Deduplication across batches**: Cross-batch candidate matching
- [ ] **API endpoint**: RESTful API for pipeline invocation
- [ ] **Schema versioning**: Support multiple canonical schema versions
- [ ] **Audit logging**: Detailed transformation audit trail
- [ ] **Plugin architecture**: Pluggable normalizers and matchers

---

## Screenshots

*Screenshots will be added after deployment.*

---

## License

This project is licensed under the MIT License.

---

## Author

Built as a production-quality data engineering demonstration.
