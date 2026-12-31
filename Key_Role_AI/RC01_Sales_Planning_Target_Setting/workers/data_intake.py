"""RC01-W01: Data Intake & Validation.

Reads source CSV data for sales planning without modifying the source file.
Validates required columns, numeric factors, duplicates and negative values.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable, Optional

FACTOR_FIELDS = (
    "prior_year_sales",
    "recent_3m_avg",
    "category_contribution",
    "seasonality_index",
    "stock_capacity",
    "manpower_capacity",
    "store_potential_score",
    "growth_opportunity",
)
REQUIRED_COLUMNS = ("entity_id", "prior_year_sales")


class DataValidationError(ValueError):
    """Raised when source data fails RC01 intake validation."""


class DataIntakeWorker:
    """Loads and validates target-planning records from a CSV file."""

    def load_csv(self, path: Path | str) -> list[dict[str, Any]]:
        source_path = Path(path)
        if not source_path.exists():
            raise DataValidationError(f"Source file not found: {source_path}")
        with source_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames or []
            missing = [col for col in REQUIRED_COLUMNS if col not in fieldnames]
            if missing:
                raise DataValidationError(
                    f"Missing required column(s): {', '.join(missing)}"
                )
            raw_rows = list(reader)
        if not raw_rows:
            raise DataValidationError("Source file contains no data rows.")
        return self.validate_rows(raw_rows)

    def validate_rows(self, raw_rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        errors: list[str] = []
        seen_ids: set[str] = set()
        records: list[dict[str, Any]] = []
        for row_number, row in enumerate(raw_rows, start=2):
            entity_id = str(row.get("entity_id", "") or "").strip()
            if not entity_id:
                errors.append(f"Row {row_number}: entity_id is required.")
                continue
            if entity_id in seen_ids:
                errors.append(f"Row {row_number}: duplicate entity_id '{entity_id}'.")
                continue
            seen_ids.add(entity_id)
            record: dict[str, Any] = {
                "entity_id": entity_id,
                "entity_name": str(row.get("entity_name", "") or "").strip(),
            }
            prior = self._parse_number(row.get("prior_year_sales"), "prior_year_sales", row_number, errors)
            record["prior_year_sales"] = prior
            for field in FACTOR_FIELDS[1:]:
                raw_value = row.get(field, "")
                if raw_value is None or str(raw_value).strip() == "":
                    record[field] = 0.0
                else:
                    record[field] = self._parse_number(raw_value, field, row_number, errors)
            records.append(record)
        if errors:
            raise DataValidationError("; ".join(errors))
        if not records:
            raise DataValidationError("No valid data rows found.")
        return records

    @staticmethod
    def _parse_number(
        raw_value: Optional[Any], field: str, row_number: int, errors: list[str]
    ) -> Optional[float]:
        if raw_value is None or str(raw_value).strip() == "":
            errors.append(f"Row {row_number}: {field} is required.")
            return None
        try:
            value = float(str(raw_value).strip())
        except ValueError:
            errors.append(f"Row {row_number}: {field} must be numeric.")
            return None
        if value < 0:
            errors.append(f"Row {row_number}: {field} cannot be negative.")
            return None
        return value
