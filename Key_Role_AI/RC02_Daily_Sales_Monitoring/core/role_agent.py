"""RC02 – Daily Sales Monitoring Role/Task Agent (development stage).

Monitors daily sales performance against targets, classifies achievement,
flags underperforming stores, and produces traceable draft reports.

Coordinates four logical workers:
- RC02-W01 Daily Sales Data Intake & Validation
- RC02-W02 Daily Sales Monitoring & Variance Analysis
- RC02-W03 Underperforming Store Identification
- RC02-W04 Daily Reporting & Traceability

The role agent produces drafts for review only. It never modifies source data,
never sends external communications and never approves thresholds or targets.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from ..workers.data_intake import DailySalesIntakeWorker
from ..workers.monitoring import DailySalesMonitoringWorker
from ..workers.reporting import DailyReportingWorker
from ..workers.underperforming import UnderperformingStoreWorker


class DailySalesMonitoringRoleAgent:
    ROLE_ID = "RC02"
    ROLE_NAME = "Daily Sales Monitoring"

    def __init__(self, thresholds: Optional[dict[str, float]] = None):
        self.intake = DailySalesIntakeWorker()
        self.monitoring = DailySalesMonitoringWorker(thresholds)
        self.underperforming = UnderperformingStoreWorker()
        self.reporting = DailyReportingWorker()
        self.records: list[dict[str, Any]] = []
        self.source_path: Optional[Path] = None
        self.monitored: list[dict[str, Any]] = []
        self.underperforming_entities: list[dict[str, Any]] = []
        self.summary: dict[str, Any] = {}

    def load_source(self, csv_path: Path | str) -> list[dict[str, Any]]:
        self.source_path = Path(csv_path)
        self.records = self.intake.load_csv(self.source_path)
        return self.records

    def evaluate_daily(
        self, targets: dict[str, float], reporting_date: str
    ) -> dict[str, Any]:
        """Monitor daily sales against targets for a specific date.

        Args:
            targets: Mapping of store name -> target sales value for the day.
            reporting_date: Date string (YYYY-MM-DD) to filter sales.
        """
        if not self.records:
            raise ValueError("Load source data before evaluating daily sales.")
        # Filter records for the reporting date
        daily_records = [
            r for r in self.records if str(r.get("billing_date", "")) == reporting_date
        ]
        if not daily_records:
            raise ValueError(f"No sales records found for date {reporting_date}.")
        # Aggregate sales per store for the day
        store_sales: dict[str, dict[str, Any]] = {}
        for record in daily_records:
            store = str(record.get("store_name", "") or "").strip()
            if not store:
                continue
            if store not in store_sales:
                store_sales[store] = {
                    "entity_id": store,
                    "entity_name": store,
                    "quantity": 0,
                    "sales_value": 0.0,
                    "record_count": 0,
                }
            try:
                qty = float(record.get("quantity", 0) or 0)
            except (TypeError, ValueError):
                qty = 0.0
            try:
                value = float(record.get("mrp_value", 0) or 0)
            except (TypeError, ValueError):
                value = 0.0
            store_sales[store]["quantity"] += qty
            store_sales[store]["sales_value"] += value
            store_sales[store]["record_count"] += 1
        # Build monitored rows with targets
        monitored_rows = []
        for store, sales in store_sales.items():
            target = targets.get(store)
            if target is None:
                # No target set for this store
                monitored_rows.append({
                    "entity_id": store,
                    "entity_name": store,
                    "target": None,
                    "actual": sales["sales_value"],
                    "quantity": sales["quantity"],
                    "record_count": sales["record_count"],
                    "achievement_pct": None,
                    "variance": None,
                    "status": "NO_TARGET",
                })
            else:
                achievement = (sales["sales_value"] / target) * 100.0 if target > 0 else None
                variance = sales["sales_value"] - target
                monitored_rows.append({
                    "entity_id": store,
                    "entity_name": store,
                    "target": target,
                    "actual": round(sales["sales_value"], 2),
                    "quantity": sales["quantity"],
                    "record_count": sales["record_count"],
                    "achievement_pct": round(achievement, 2) if achievement is not None else None,
                    "variance": round(variance, 2),
                    "status": self.monitoring.classify(achievement),
                })
        self.monitored = monitored_rows
        self.summary = self.monitoring.summarise(monitored_rows)
        # Identify underperforming entities
        self.underperforming_entities = self.underperforming.identify(monitored_rows)
        return {
            "reporting_date": reporting_date,
            "monitored": self.monitored,
            "summary": self.summary,
            "underperforming": self.underperforming_entities,
        }

    def build_draft_report(
        self,
        reporting_date: str,
        entity_scope: str,
        limitations: str,
    ) -> dict[str, Any]:
        if not self.source_path or not self.monitored:
            raise ValueError("Run load_source and evaluate_daily first.")
        content = {
            "reporting_date": reporting_date,
            "monitored": self.monitored,
            "summary": self.summary,
            "underperforming": self.underperforming_entities,
        }
        return self.reporting.build_report(
            title="RC02 Daily Sales Monitoring Draft Report",
            reporting_period=reporting_date,
            entity_scope=entity_scope,
            source_references=[str(self.source_path)],
            calculation=(
                "Daily sales value aggregated per store from source CSV; "
                "achievement = actual sales value / target * 100; "
                "variance = actual - target; status classified by thresholds."
            ),
            output_type="DRAFT_DAILY_SALES_MONITORING_REPORT",
            limitations=limitations,
            validation_status="DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW",
            reliability_level="MEDIUM_CONFIDENCE",
            content=content,
        )
