"""RC03-W02: Store Performance Metrics Calculation.

Computes store-level performance metrics from sales and stock data:
- Total sales value, quantity, transaction count, ASP per store
- Stock on hand value and ageing per store
- Performance classification against approved thresholds
"""
from __future__ import annotations

from typing import Any, Optional


APPROVED_THRESHOLDS = {
    "excellent_min": 100.0,   # >= 100% of avg store performance
    "good_min": 80.0,         # 80-99%
    "average_min": 60.0,      # 60-79%
    "poor_min": 40.0,         # 40-59%
    # below 40% = underperforming
}
STATUSES = ("EXCELLENT", "GOOD", "AVERAGE", "POOR", "UNDERPERFORMING")


class StorePerformanceMetricsError(ValueError):
    """Raised when store metrics computation inputs are invalid."""


class StorePerformanceMetricsWorker:
    """Computes store-level performance metrics and classification."""

    def __init__(self, thresholds: Optional[dict[str, float]] = None):
        self.thresholds = self._validate_thresholds(
            thresholds if thresholds is not None else APPROVED_THRESHOLDS
        )

    @staticmethod
    def _validate_thresholds(thresholds: dict[str, float]) -> dict[str, float]:
        required = ("excellent_min", "good_min", "average_min", "poor_min")
        try:
            values = {key: float(thresholds[key]) for key in required}
        except (KeyError, TypeError, ValueError) as exc:
            raise StorePerformanceMetricsError(
                "Thresholds must include excellent_min, good_min, average_min and poor_min."
            ) from exc
        if not (values["excellent_min"] > values["good_min"] > values["average_min"] > values["poor_min"] > 0):
            raise StorePerformanceMetricsError(
                "Thresholds must satisfy excellent_min > good_min > average_min > poor_min > 0."
            )
        return values

    def compute(
        self,
        sales_records: list[dict[str, Any]],
        stock_records: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        # Aggregate sales per store
        store_sales: dict[str, dict[str, Any]] = {}
        for record in sales_records:
            store = record["store_name"]
            if store not in store_sales:
                store_sales[store] = {
                    "store_name": store,
                    "total_sales_value": 0.0,
                    "total_quantity": 0,
                    "transaction_count": 0,
                }
            store_sales[store]["total_sales_value"] += record["mrp_value"]
            store_sales[store]["total_quantity"] += record["quantity"]
            store_sales[store]["transaction_count"] += 1

        # Aggregate stock per store
        store_stock: dict[str, dict[str, Any]] = {}
        for record in stock_records:
            store = record["store_name"]
            if store not in store_stock:
                store_stock[store] = {
                    "soh_value": 0.0,
                    "soh_qty": 0,
                    "stock_items": 0,
                    "total_stock_age_days": 0,
                }
            store_stock[store]["soh_value"] += record["mrp_value"]
            store_stock[store]["soh_qty"] += record["soh_qty"]
            store_stock[store]["stock_items"] += 1
            store_stock[store]["total_stock_age_days"] += record["stock_age_days"]

        # Combine and compute derived metrics
        all_stores = set(store_sales.keys()) | set(store_stock.keys())
        metrics: list[dict[str, Any]] = []
        for store in all_stores:
            sales = store_sales.get(store, {
                "total_sales_value": 0.0, "total_quantity": 0, "transaction_count": 0,
            })
            stock = store_stock.get(store, {
                "soh_value": 0.0, "soh_qty": 0, "stock_items": 0, "total_stock_age_days": 0,
            })
            sales_value = sales["total_sales_value"]
            quantity = sales["total_quantity"]
            txn_count = sales["transaction_count"]
            asp = (sales_value / quantity) if quantity > 0 else 0.0
            soh_value = stock["soh_value"]
            soh_qty = stock["soh_qty"]
            stock_items = stock["stock_items"]
            avg_stock_age = (
                stock["total_stock_age_days"] / stock_items if stock_items > 0 else 0.0
            )
            metrics.append({
                "store_name": store,
                "total_sales_value": round(sales_value, 2),
                "total_quantity": quantity,
                "transaction_count": txn_count,
                "asp": round(asp, 2),
                "soh_value": round(soh_value, 2),
                "soh_qty": soh_qty,
                "stock_items": stock_items,
                "avg_stock_age_days": round(avg_stock_age, 1),
                "sales_to_soh_ratio": round(sales_value / soh_value, 2) if soh_value > 0 else 0.0,
            })
        return metrics

    def classify(self, performance_score: float) -> str:
        if performance_score >= self.thresholds["excellent_min"]:
            return "EXCELLENT"
        if performance_score >= self.thresholds["good_min"]:
            return "GOOD"
        if performance_score >= self.thresholds["average_min"]:
            return "AVERAGE"
        if performance_score >= self.thresholds["poor_min"]:
            return "POOR"
        return "UNDERPERFORMING"

    def summarise(self, metrics: list[dict[str, Any]]) -> dict[str, Any]:
        counts = {status: 0 for status in STATUSES}
        total_sales = sum(m["total_sales_value"] for m in metrics)
        total_quantity = sum(m["total_quantity"] for m in metrics)
        total_txn = sum(m["transaction_count"] for m in metrics)
        total_soh = sum(m["soh_value"] for m in metrics)
        for m in metrics:
            counts[m.get("performance_class", "UNDERPERFORMING")] = (
                counts.get(m.get("performance_class", "UNDERPERFORMING"), 0) + 1
            )
        return {
            "store_count": len(metrics),
            "total_sales_value": round(total_sales, 2),
            "total_quantity": total_quantity,
            "total_transactions": total_txn,
            "total_soh_value": round(total_soh, 2),
            "average_asp": round((total_sales / total_quantity) if total_quantity > 0 else 0.0, 2),
            "status_counts": counts,
            "underperforming_stores": [
                m["store_name"] for m in metrics if m.get("performance_class") == "UNDERPERFORMING"
            ],
        }
