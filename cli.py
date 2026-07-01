"""
cli.py — Command-line interface for the Candidate Data Transformer.

Parses command-line arguments and returns a typed namespace.
Uses argparse for broad compatibility (no extra dependencies).
"""

import argparse
import sys
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="candidate-transformer",
        description=(
            "Multi-Source Candidate Data Transformer — ingest candidate data "
            "from CSV and resume files, normalize, merge, and produce a "
            "canonical JSON profile."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py --csv input/recruiter.csv --resume input/resume.docx "
            "--config config/default_config.json\n"
            "  python main.py --csv input/recruiter.csv --resume input/resume.docx "
            "--config config/custom_config.json --output output/custom_output.json\n"
        ),
    )

    parser.add_argument(
        "--csv",
        type=str,
        required=True,
        help="Path to the recruiter CSV file.",
    )
    parser.add_argument(
        "--resume",
        type=str,
        required=True,
        help="Path to the resume .docx file.",
    )
    parser.add_argument(
        "--config",
        type=str,
        required=True,
        help="Path to the runtime configuration JSON file.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help=(
            "Path to the output JSON file.  Defaults to "
            "output/<config_name>_output.json."
        ),
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity level (default: INFO).",
    )

    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse and validate CLI arguments.

    Args:
        argv: Optional list of arguments (defaults to ``sys.argv[1:]``).

    Returns:
        Parsed argument namespace.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # Derive default output path from config name.
    if args.output is None:
        config_stem = Path(args.config).stem
        output_name = config_stem.replace("_config", "_output")
        args.output = str(Path("output") / f"{output_name}.json")

    return args
