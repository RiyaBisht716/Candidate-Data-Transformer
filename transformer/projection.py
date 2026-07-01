"""
projection.py — Projection layer for converting canonical records into
requested output shapes based on runtime configuration.

The projection layer:
  • Selects which fields to include
  • Renames fields (via the ``from`` key)
  • Optionally includes/excludes confidence and provenance
  • Applies the ``on_missing`` policy (null / omit / error)

IMPORTANT: This layer never modifies the canonical record.
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


class ProjectionError(Exception):
    """Raised when the projection layer encounters an unrecoverable error."""


def project(
    canonical: dict[str, Any],
    config: dict[str, Any],
    confidence_scores: dict[str, float] | None = None,
    provenance: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Project a canonical record into the configured output shape.

    Args:
        canonical: The full internal canonical candidate record.
        config: Runtime configuration dict with keys ``fields``,
                ``include_confidence``, ``include_provenance``, ``on_missing``.
        confidence_scores: Optional confidence scores dict.
        provenance: Optional provenance entries list.

    Returns:
        Projected output dictionary.

    Raises:
        ProjectionError: If ``on_missing`` is ``"error"`` and a required
                         field is missing.
    """
    fields = config.get("fields", [])
    include_confidence = config.get("include_confidence", True)
    include_provenance = config.get("include_provenance", True)
    on_missing = config.get("on_missing", "null")

    output: dict[str, Any] = {}

    for field_spec in fields:
        output_path = field_spec.get("path")
        source_path = field_spec.get("from", output_path)

        if not output_path:
            continue

        value = _resolve_path(canonical, source_path)

        if value is None:
            if on_missing == "omit":
                logger.debug("Omitting missing field: %s", output_path)
                continue
            elif on_missing == "error":
                msg = f"Required field missing: {output_path} (from '{source_path}')"
                logger.error(msg)
                raise ProjectionError(msg)
            else:
                # Default: null
                output[output_path] = None
        else:
            output[output_path] = value

    # Attach confidence if requested.
    if include_confidence and confidence_scores:
        output["overall_confidence"] = confidence_scores.get("overall_confidence", 0.0)
        output["field_confidences"] = {
            k: v for k, v in confidence_scores.items() if k != "overall_confidence"
        }

    # Attach provenance if requested.
    if include_provenance and provenance is not None:
        output["provenance"] = provenance

    logger.info("Projection complete — %d fields in output.", len(output))
    return output


# ── Private helpers ─────────────────────────────────────────────────────────

def _resolve_path(data: dict[str, Any], path: str) -> Any:
    """Resolve a dotted/indexed path against a dictionary.

    Supports:
      - Simple keys:       ``"full_name"``
      - Array indexing:    ``"emails[0]"``
      - Nested paths:      ``"experience[0].company"``

    Returns:
        The resolved value or ``None`` if the path cannot be resolved.
    """
    # Split on dots for nested access.
    parts = path.split(".")
    current: Any = data

    for part in parts:
        if current is None:
            return None

        # Check for array indexing like "emails[0]".
        match = re.match(r"^(\w+)\[(\d+)\]$", part)
        if match:
            key, index = match.group(1), int(match.group(2))
            if isinstance(current, dict):
                current = current.get(key)
            else:
                return None
            if isinstance(current, list) and 0 <= index < len(current):
                current = current[index]
            else:
                return None
        else:
            if isinstance(current, dict):
                current = current.get(part)
            else:
                return None

    return current
