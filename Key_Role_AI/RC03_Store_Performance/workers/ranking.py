"""RC03-W03: Store Ranking & Comparison.

Ranks stores by performance metrics and assigns performance classes.
"""
from __future__ import annotations

from typing import Any


class StoreRankingError(ValueError):
    """Raised when store ranking inputs are invalid."""


class StoreRankingWorker:
    """Ranks stores by total sales value and assigns performance classes."""

    def rank(
        self,
        metrics: list[dict[str, Any]],
        thresholds: dict[str, float],
    ) -> list[dict[str, Any]]:
        if not metrics:
            raise StoreRankingError("At least one store metric is required.")
        required = ("excellent_min", "good_min", "average_min", "poor_min")
        for key in required:
            if key not in thresholds:
                raise StoreRankingError(f"Missing threshold: {key}")

        # Compute average sales value for relative performance scoring
        avg_sales = sum(m["total_sales_value"] for m in metrics) / len(metrics)

        ranked: list[dict[str, Any]] = []
        for m in metrics:
            performance_score = (
                (m["total_sales_value"] / avg_sales) * 100.0 if avg_sales > 0 else 0.0
            )
            if performance_score >= thresholds["excellent_min"]:
                perf_class = "EXCELLENT"
            elif performance_score >= thresholds["good_min"]:
                perf_class = "GOOD"
            elif performance_score >= thresholds["average_min"]:
                perf_class = "AVERAGE"
            elif performance_score >= thresholds["poor_min"]:
                perf_class = "POOR"
            else:
                perf_class = "UNDERPERFORMING"
            ranked.append({
                **m,
                "performance_score": round(performance_score, 2),
                "performance_class": perf_class,
            })

        # Sort by total sales value descending, then by store name for determinism
        ranked.sort(key=lambda m: (-m["total_sales_value"], m["store_name"]))

        # Assign ranks (1 = best)
        for i, m in enumerate(ranked, start=1):
            m["rank"] = i

        return ranked
