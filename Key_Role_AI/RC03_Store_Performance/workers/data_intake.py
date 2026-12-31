"""RC03-W01: Store Data Intake & Validation.

Reads store sales and stock source CSVs without modifying them.
Validates required columns, numeric values, and date parsing.
"""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Optional


SALES_REQUIRED_COLUMNS = ("Billing Date", "STORE_NAME", "Quantity", "MRP VALUE")
STOCK_REQUIRED_COLUMNS = ("STORE_NAME", "ITEM_DESCRIPTION", "UNIT_MRP", "SOH_QTY", "MRP VALUE")


class StoreDataValidationError(ValueError):
    """Raised when store source data fails RC03 intake validation."""


class StoreDataIntakeWorker:
    """Loads and validates store sales and stock records from source CSVs."""

    def load_sales_csv(self, path: Path | str) -> list[dict[str, Any]]:
        source_path = Path(path)
        if not source_path.exists():
            raise StoreDataValidationError(f"Source file not found: {source_path}")
        with source_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames or []
            missing = [col for col in SALES_REQUIRED_COLUMNS if col not in fieldnames]
            if missing:
                raise StoreDataValidationError(
                    f"Missing required column(s): {', '.join(missing)}"
                )
            raw_rows = list(reader)
        if not raw_rows:
            raise StoreDataValidationError("Source file contains no data rows.")
        return self.validate_sales_rows(raw_rows)

    def load_stock_csv(self, path: Path | str) -> list[dict[str, Any]]:
        source_path = Path(path)
        if not source_path.exists():
            raise StoreDataValidationError(f"Source file not found: {source_path}")
        with source_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames or []
            missing = [col for col in STOCK_REQUIRED_COLUMNS if col not in fieldnames]
            if missing:
                raise StoreDataValidationError(
                    f"Missing required column(s): {', '.join(missing)}"
                )
            raw_rows = list(reader)
        if not raw_rows:
            raise StoreDataValidationError("Source file contains no data rows.")
        return self.validate_stock_rows(raw_rows)

    def validate_sales_rows(self, raw_rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        errors: list[str] = []
        records: list[dict[str, Any]] = []
        for row_number, row in enumerate(raw_rows, start=2):
            billing_date = str(row.get("Billing Date", "") or "").strip()
            if not billing_date:
                errors.append(f"Row {row_number}: Billing Date is required.")
                continue
            try:
                parsed_date = datetime.strptime(billing_date, "%Y-%m-%d").date()
                record_date = parsed_date.isoformat()
            except ValueError:
                errors.append(f"Row {row_number}: Billing Date '{billing_date}' is not valid (YYYY-MM-DD).")
                continue
            store_name = str(row.get("STORE_NAME", "") or "").strip()
            if not store_name:
                errors.append(f"Row {row_number}: STORE_NAME is required.")
                continue
            quantity = self._parse_number(row.get("Quantity"), "Quantity", row_number, errors)
            mrp_value = self._parse_number(row.get("MRP VALUE"), "MRP VALUE", row_number, errors)
            records.append({
                "billing_date": record_date,
                "store_name": store_name,
                "quantity": quantity if quantity is not None else 0,
                "mrp_value": mrp_value if mrp_value is not None else 0.0,
                "category": str(row.get("Category", "") or "").strip(),
                "brand_name": str(row.get("Brand Name", "") or "").strip(),
                "region_name": str(row.get("REGION_NAME", "") or "").strip(),
            })
        if errors:
            raise StoreDataValidationError("; ".join(errors))
        if not records:
            raise StoreDataValidationError("No valid data rows found.")
        return records

    def validate_stock_rows(self, raw_rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        errors: list[str] = []
        records: list[dict[str, Any]] = []
        for row_number, row in enumerate(raw_rows, start=2):
            store_name = str(row.get("STORE_NAME", "") or "").strip()
            if not store_name:
                errors.append(f"Row {row_number}: STORE_NAME is required.")
                continue
            item_desc = str(row.get("ITEM_DESCRIPTION", "") or "").strip()
            unit_mrp = self._parse_number(row.get("UNIT_MRP"), "UNIT_MRP", row_number, errors)
            soh_qty = self._parse_number(row.get("SOH_QTY"), "SOH_QTY", row_number, errors)
            mrp_value = self._parse_number(row.get("MRP VALUE"), "MRP VALUE", row_number, errors)
            records.append({
                "store_name": store_name,
                "item_description": item_desc,
                "unit_mrp": unit_mrp if unit_mrp is not None else 0.0,
                "soh_qty": soh_qty if soh_qty is not None else 0,
                "mrp_value": mrp_value if mrp_value is not None else 0.0,
                "category": str(row.get("Category", "") or "").strip(),
                "brand_name": str(row.get("Brand Name", "") or "").strip(),
                "age_bucket": str(row.get("AGE_BUCKET", "") or "").strip(),
                "stock_age_days": self._parse_number(row.get("STOCK_AGE_DAYS"), "STOCK_AGE_DAYS", row_number, errors) or 0,
            })
        if errors:
            raise StoreDataValidationError("; ".join(errors))
        if not records:
            raise StoreDataValidationError("No valid data rows found.")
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
