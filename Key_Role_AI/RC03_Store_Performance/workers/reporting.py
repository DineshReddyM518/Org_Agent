"""RC03-W04: Store Performance Reporting & Traceability.

Builds draft store performance reports carrying mandatory evidence fields
required by GOV-12 and GOV-13 (source, period, scope, calculation, limitations,
validation status, reliability classification).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RELIABILITY_LEVELS = (
    "VERIFIED",
    "HIGH_CONFIDENCE",
    "MEDIUM_CONFIDENCE",
    "LOW_CONFIDENCE",
    "UNVERIFIABLE",
)
REQUIRED_TEXT_FIELDS = (
    "title",
    "reporting_period",
    "entity_scope",
    "calculation",
    "output_type",
    "limitations",
    "validation_status",
)


class StoreReportingError(ValueError):
    """Raised when a store performance report is missing mandatory traceability fields."""


class StoreReportingWorker:
    """Creates and saves traceable store performance draft reports."""

    def build_report(
        self,
        *,
        title: str,
        reporting_period: str,
        entity_scope: str,
        source_references: list[str],
        calculation: str,
        output_type: str,
        limitations: str,
        validation_status: str,
        reliability_level: str,
        content: dict[str, Any],
    ) -> dict[str, Any]:
        values = {
            "title": title,
            "reporting_period": reporting_period,
            "entity_scope": entity_scope,
            "calculation": calculation,
            "output_type": output_type,
            "limitations": limitations,
            "validation_status": validation_status,
        }
        for field, value in values.items():
            if not str(value or "").strip():
                raise StoreReportingError(f"Report field '{field}' is required.")
        if not source_references:
            raise StoreReportingError("At least one source reference is required.")
        if reliability_level not in RELIABILITY_LEVELS:
            raise StoreReportingError(
                f"Reliability level must be one of {', '.join(RELIABILITY_LEVELS)}."
            )
        return {
            "report_status": "DRAFT_PENDING_REVIEW",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            **values,
            "source_references": list(source_references),
            "reliability_level": reliability_level,
            "content": content,
        }

    def save_report(
        self, report: dict[str, Any], output_dir: Path | str, filename: str
    ) -> Path:
        if not filename.endswith(".json"):
            raise StoreReportingError("Report filename must end with .json.")
        target_dir = Path(output_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / filename
        target_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return target_path
