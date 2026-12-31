"""RC03 – Store Performance Role/Task Agent (development stage).

Analyzes store-level performance metrics including sales volume, value,
stock productivity, and underperforming store identification. Produces
traceable draft reports for review.

Coordinates four logical workers:
- RC03-W01 Store Data Intake & Validation
- RC03-W02 Store Performance Metrics Calculation
- RC03-W03 Store Ranking & Comparison
- RC03-W04 Store Performance Reporting & Traceability

The role agent produces drafts for review only. It never modifies source data,
never sends external communications and never approves thresholds or targets.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from ..workers.data_intake import StoreDataIntakeWorker
from ..workers.metrics import StorePerformanceMetricsWorker
from ..workers.ranking import StoreRankingWorker
from ..workers.reporting import StoreReportingWorker


class StorePerformanceRoleAgent:
    ROLE_ID = "RC03"
    ROLE_NAME = "Store Performance"

    def __init__(self, thresholds: Optional[dict[str, float]] = None):
        self.intake = StoreDataIntakeWorker()
        self.metrics = StorePerformanceMetricsWorker(thresholds)
        self.ranking = StoreRankingWorker()
        self.reporting = StoreReportingWorker()
        self.sales_records: list[dict[str, Any]] = []
        self.stock_records: list[dict[str, Any]] = []
        self.source_sales_path: Optional[Path] = None
        self.source_stock_path: Optional[Path] = None
        self.store_metrics: list[dict[str, Any]] = []
        self.ranked_stores: list[dict[str, Any]] = []
        self.summary: dict[str, Any] = {}

    def load_sales_source(self, csv_path: Path | str) -> list[dict[str, Any]]:
        self.source_sales_path = Path(csv_path)
        self.sales_records = self.intake.load_sales_csv(self.source_sales_path)
        return self.sales_records

    def load_stock_source(self, csv_path: Path | str) -> list[dict[str, Any]]:
        self.source_stock_path = Path(csv_path)
        self.stock_records = self.intake.load_stock_csv(self.source_stock_path)
        return self.stock_records

    def compute_store_metrics(self) -> dict[str, Any]:
        if not self.sales_records:
            raise ValueError("Load sales source data before computing metrics.")
        self.store_metrics = self.metrics.compute(self.sales_records, self.stock_records)
        self.summary = self.metrics.summarise(self.store_metrics)
        return {"store_metrics": self.store_metrics, "summary": self.summary}

    def rank_stores(self) -> list[dict[str, Any]]:
        if not self.store_metrics:
            raise ValueError("Compute store metrics before ranking.")
        self.ranked_stores = self.ranking.rank(self.store_metrics, self.metrics.thresholds)
        return self.ranked_stores

    def build_draft_report(
        self,
        reporting_period: str,
        entity_scope: str,
        limitations: str,
    ) -> dict[str, Any]:
        if not self.source_sales_path or not self.ranked_stores:
            raise ValueError("Run load_sales_source, compute_store_metrics and rank_stores first.")
        content = {
            "reporting_period": reporting_period,
            "store_metrics": self.store_metrics,
            "ranked_stores": self.ranked_stores,
            "summary": self.summary,
        }
        source_refs = [str(self.source_sales_path)]
        if self.source_stock_path:
            source_refs.append(str(self.source_stock_path))
        return self.reporting.build_report(
            title="RC03 Store Performance Draft Report",
            reporting_period=reporting_period,
            entity_scope=entity_scope,
            source_references=source_refs,
            calculation=(
                "Store-level metrics computed from sales transactions (value, quantity, "
                "transaction count, ASP) and stock on hand (SOH value, ageing). Stores "
                "ranked by total sales value; underperforming flagged below thresholds."
            ),
            output_type="DRAFT_STORE_PERFORMANCE_REPORT",
            limitations=limitations,
            validation_status="DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW",
            reliability_level="MEDIUM_CONFIDENCE",
            content=content,
        )
