"""RC01 – Sales Planning & Target Setting Role/Task Agent (development stage).

Coordinates the four RC01 logical workers:
- RC01-W01 Data Intake & Validation
- RC01-W02 Target Allocation
- RC01-W03 Monitoring & Variance Analysis
- RC01-W04 Reporting & Traceability

The role agent produces drafts for review only. It never modifies source data,
never sends external communications and never approves thresholds or targets.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from ..workers.data_intake import DataIntakeWorker
from ..workers.monitoring import MonitoringWorker
from ..workers.reporting import ReportingWorker
from ..workers.target_allocation import TargetAllocationWorker


class SalesPlanningRoleAgent:
    ROLE_ID = "RC01"
    ROLE_NAME = "Sales Planning & Target Setting"

    def __init__(self, thresholds: Optional[dict[str, float]] = None):
        self.intake = DataIntakeWorker()
        self.allocation = TargetAllocationWorker()
        self.monitoring = MonitoringWorker(thresholds)
        self.reporting = ReportingWorker()
        self.records: list[dict[str, Any]] = []
        self.source_path: Optional[Path] = None
        self.target_plan: list[dict[str, Any]] = []
        self.monitored: list[dict[str, Any]] = []
        self.summary: dict[str, Any] = {}

    def load_source(self, csv_path: Path | str) -> list[dict[str, Any]]:
        self.source_path = Path(csv_path)
        self.records = self.intake.load_csv(self.source_path)
        return self.records

    def build_target_plan(
        self, total_target: float, weights: dict[str, float]
    ) -> list[dict[str, Any]]:
        if not self.records:
            raise ValueError("Load source data before building a target plan.")
        self.target_plan = self.allocation.allocate(total_target, self.records, weights)
        return self.target_plan

    def evaluate(self, actuals: dict[str, float]) -> dict[str, Any]:
        if not self.target_plan:
            raise ValueError("Build a target plan before evaluating actuals.")
        rows = []
        for plan_row in self.target_plan:
            entity_id = plan_row["entity_id"]
            if entity_id not in actuals:
                raise ValueError(f"Missing actual for entity '{entity_id}'.")
            rows.append(
                {
                    "entity_id": entity_id,
                    "target": plan_row["allocated_target"],
                    "actual": actuals[entity_id],
                }
            )
        self.monitored = self.monitoring.monitor(rows)
        self.summary = self.monitoring.summarise(self.monitored)
        return {"monitored": self.monitored, "summary": self.summary}

    def build_draft_report(
        self,
        reporting_period: str,
        entity_scope: str,
        limitations: str,
    ) -> dict[str, Any]:
        if not self.source_path or not self.monitored:
            raise ValueError("Run load_source, build_target_plan and evaluate first.")
        content = {
            "target_plan": [
                {
                    "entity_id": row["entity_id"],
                    "entity_name": row.get("entity_name", ""),
                    "allocated_target": str(row["allocated_target"]),
                    "target_share": round(row["target_share"], 6),
                }
                for row in self.target_plan
            ],
            "monitored": self.monitored,
            "summary": self.summary,
        }
        return self.reporting.build_report(
            title="RC01 Sales Target Plan & Performance Draft",
            reporting_period=reporting_period,
            entity_scope=entity_scope,
            source_references=[str(self.source_path)],
            calculation=(
                "Weighted proportional allocation of the total target based on "
                "configured allocation factors and weights; actual-vs-target "
                "achievement classified with configured thresholds."
            ),
            output_type="DRAFT_TARGET_AND_MONITORING_REPORT",
            limitations=limitations,
            validation_status="DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW",
            reliability_level="MEDIUM_CONFIDENCE",
            content=content,
        )
