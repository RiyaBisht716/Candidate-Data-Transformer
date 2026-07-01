"""
main.py — Entry point for the Multi-Source Candidate Data Transformer.

Orchestrates the full pipeline:
  Input → Reader → Parser → Extraction → Normalization → Merge →
  Conflict Resolution → Confidence Scoring → Provenance Tracking →
  Projection Layer → Validation → Output JSON

The pipeline is deterministic: same input always generates same output.
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any

from cli import parse_args
from parser.csv_reader import read_csv
from parser.resume_parser import parse_resume
from transformer.merge import match_candidates, merge_records
from transformer.confidence import score_candidate
from transformer.provenance import build_provenance
from transformer.projection import project, ProjectionError
from validator import validate_output, validate_projected_output

logger = logging.getLogger("candidate_transformer")


def setup_logging(level: str = "INFO") -> None:
    """Configure root logging with a consistent format."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def load_config(config_path: str) -> dict[str, Any]:
    """Load and return the runtime configuration JSON.

    Returns an empty config on failure (pipeline continues with defaults).
    """
    path = Path(config_path)
    if not path.exists():
        logger.warning("Config file not found: %s — using defaults.", path)
        return {}

    try:
        with open(path, "r", encoding="utf-8") as f:
            config = json.load(f)
        logger.info("Loaded config from %s.", path)
        return config
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Failed to load config %s: %s — using defaults.", path, exc)
        return {}


def run_pipeline(
    csv_path: str,
    resume_path: str,
    config_path: str,
    output_path: str,
) -> dict[str, Any]:
    """Execute the full candidate transformation pipeline.

    Args:
        csv_path: Path to the recruiter CSV file.
        resume_path: Path to the resume .docx file.
        config_path: Path to the runtime config JSON.
        output_path: Path to write the output JSON.

    Returns:
        The final output dictionary (also written to disk).
    """
    result: dict[str, Any] = {
        "status": "success",
        "warnings": [],
        "validation_errors": [],
        "output": None,
    }

    # ── Step 1: Read sources ────────────────────────────────────────────
    logger.info("═══ STEP 1: Reading sources ═══")

    csv_records: list[dict[str, Any]] = []
    try:
        csv_records = read_csv(csv_path)
    except FileNotFoundError:
        result["warnings"].append(f"CSV file not found: {csv_path}")
        logger.warning("CSV file not found — continuing with resume only.")

    resume_record: dict[str, Any] | None = None
    try:
        resume_record = parse_resume(resume_path)
    except FileNotFoundError:
        result["warnings"].append(f"Resume file not found: {resume_path}")
        logger.warning("Resume file not found — continuing with CSV only.")

    if not csv_records and not resume_record:
        result["status"] = "error"
        result["warnings"].append("No data sources available.")
        logger.error("No data sources available — aborting pipeline.")
        _write_output(output_path, result)
        return result

    # ── Step 2: Match & Merge ───────────────────────────────────────────
    logger.info("═══ STEP 2: Matching & Merging ═══")

    # Find the CSV record that matches the resume (if any).
    matched_csv: dict[str, Any] | None = None
    unmatched_csv: list[dict[str, Any]] = []

    for record in csv_records:
        if resume_record and match_candidates(record, resume_record):
            matched_csv = record
            logger.info("Matched CSV record to resume: %s", record.get("name"))
        else:
            unmatched_csv.append(record)

    # Merge matched pair into canonical profile.
    canonical = merge_records(matched_csv, resume_record)

    # ── Step 3: Confidence Scoring ──────────────────────────────────────
    logger.info("═══ STEP 3: Confidence Scoring ═══")
    confidence_scores = score_candidate(matched_csv, resume_record)

    # ── Step 4: Provenance Tracking ─────────────────────────────────────
    logger.info("═══ STEP 4: Provenance Tracking ═══")
    provenance = build_provenance(matched_csv, resume_record)

    # Attach to canonical record.
    canonical["provenance"] = provenance
    canonical["overall_confidence"] = confidence_scores.get("overall_confidence", 0.0)

    # ── Step 5: Validate canonical record ───────────────────────────────
    logger.info("═══ STEP 5: Validating canonical record ═══")
    canonical_errors = validate_output(canonical)
    if canonical_errors:
        result["validation_errors"].extend(canonical_errors)
        logger.warning("Canonical record has %d validation issue(s).", len(canonical_errors))

    # ── Step 6: Projection ──────────────────────────────────────────────
    logger.info("═══ STEP 6: Applying projection ═══")
    config = load_config(config_path)

    try:
        projected = project(canonical, config, confidence_scores, provenance)
    except ProjectionError as exc:
        result["status"] = "error"
        result["warnings"].append(str(exc))
        projected = canonical  # Fall back to canonical.

    # ── Step 7: Validate projected output ───────────────────────────────
    logger.info("═══ STEP 7: Validating projected output ═══")
    projected_errors = validate_projected_output(projected)
    if projected_errors:
        result["validation_errors"].extend(projected_errors)

    # ── Step 8: Write output ────────────────────────────────────────────
    logger.info("═══ STEP 8: Writing output ═══")
    result["output"] = projected

    _write_output(output_path, projected)

    if result["validation_errors"]:
        result["status"] = "success_with_warnings"

    logger.info("Pipeline complete — status=%s", result["status"])
    logger.info("Output written to: %s", output_path)

    return result


def _write_output(path: str, data: Any) -> None:
    """Write data to a JSON file, creating directories as needed."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        logger.info("Output written to %s.", output_path)
    except OSError as exc:
        logger.error("Failed to write output to %s: %s", output_path, exc)


def main() -> None:
    """Main entry point — parse CLI args and run the pipeline."""
    args = parse_args()
    setup_logging(args.log_level)

    logger.info("╔══════════════════════════════════════════════════════════╗")
    logger.info("║   Multi-Source Candidate Data Transformer               ║")
    logger.info("╚══════════════════════════════════════════════════════════╝")
    logger.info("CSV:    %s", args.csv)
    logger.info("Resume: %s", args.resume)
    logger.info("Config: %s", args.config)
    logger.info("Output: %s", args.output)

    result = run_pipeline(args.csv, args.resume, args.config, args.output)

    # Print summary to stdout.
    print(f"\n[OK] Pipeline complete — status: {result['status']}")
    print(f"  Output: {args.output}")
    if result.get("warnings"):
        print(f"  Warnings: {len(result['warnings'])}")
        for w in result["warnings"]:
            print(f"    [WARN] {w}")
    if result.get("validation_errors"):
        print(f"  Validation issues: {len(result['validation_errors'])}")
        for e in result["validation_errors"]:
            print(f"    [ERROR] {e}")


if __name__ == "__main__":
    main()
