"""RC02-W01: Daily Sales Data Intake & Validation.

Reads the daily sales source CSV (LF DB1_Master Sheet Sale.csv) without modifying it.
Validates required columns, numeric values, and date parsing.
"""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Optional


REQUIRED_COLUMNS = ("Billing Date", "STORE_NAME", "Quantity", "MRP VALUE")


class DailySalesDataValidationError(ValueError):
    """Raised when daily sales source data fails RC02 intake validation."""


class DailySalesIntakeWorker:
    """Loads and validates daily sales records from the source CSV."""

    REQUIRED_COLUMNS = REQUIRED_COLUMNS

    def load_csv(self, path: Path | str) -> list[dict[str, Any]]:
        source_path = Path(path)
        if not source_path.exists():
            raise DailySalesDataValidationError(f"Source file not found: {source_path}")
        with source_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames or []
            missing = [col for col in self.REQUIRED_COLUMNS if col not in fieldnames]
            if missing:
                raise DailySalesDataValidationError(
                    f"Missing required column(s): {', '.join(missing)}"
                )
            raw_rows = list(reader)
        if not raw_rows:
            raise DailySalesDataValidationError("Source file contains no data rows.")
        return self.validate_rows(raw_rows)

    def validate_rows(self, raw_rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        errors: list[str] = []
        records: list[dict[str, Any]] = []
        for row_number, row in enumerate(raw_rows, start=2):
            record: dict[str, Any] = {}
            # Billing date - required and must be parseable
            billing_date = str(row.get("Billing Date", "") or "").strip()
            if not billing_date:
                errors.append(f"Row {row_number}: Billing Date is required.")
                continue
            try:
                parsed_date = datetime.strptime(billing_date, "%Y-%m-%d").date()
                record["billing_date"] = parsed_date.isoformat()
            except ValueError:
                errors.append(f"Row {row_number}: Billing Date '{billing_date}' is not a valid date (YYYY-MM-DD).")
                continue
            # Store name - required
            store_name = str(row.get("STORE_NAME", "") or "").strip()
            if not store_name:
                errors.append(f"Row {row_number}: STORE_NAME is required.")
                continue
            record["store_name"] = store_name
            # Quantity - numeric, non-negative
            quantity = self._parse_number(row.get("Quantity"), "Quantity", row_number, errors)
            record["quantity"] = quantity if quantity is not None else 0
            # MRP VALUE - numeric, non-negative
            mrp_value = self._parse_number(row.get("MRP VALUE"), "MRP VALUE", row_number, errors)
            record["mrp_value"] = mrp_value if mrp_value is not None else 0.0
            # Optional fields
            record["category"] = str(row.get("Category", "") or "").strip()
            record["brand_name"] = str(row.get("Brand Name", "") or "").strip()
            record["region_name"] = str(row.get("REGION_NAME", "") or "").strip()
            records.append(record)
        if errors:
            raise DailySalesDataValidationError("; ".join(errors))
        if not records:
            raise DailySalesDataValidationError("No valid data rows found.")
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
