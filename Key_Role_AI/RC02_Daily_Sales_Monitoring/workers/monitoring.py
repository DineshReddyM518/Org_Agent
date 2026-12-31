"""RC02-W02: Daily Sales Monitoring & Variance Analysis.

Classifies daily sales achievement against targets using approved thresholds:
 >=100% ON_TRACK, 90-99% MONITOR, 75-89% WARNING, <75% CRITICAL.
"""
from __future__ import annotations

from typing import Any, Optional


APPROVED_THRESHOLDS = {
    "on_track_min": 100.0,
    "monitor_min": 90.0,
    "warning_min": 75.0,
}
STATUSES = ("ON_TRACK", "MONITOR", "WARNING", "CRITICAL", "NO_TARGET")


class DailySalesMonitoringError(ValueError):
    """Raised when daily sales monitoring inputs or thresholds are invalid."""


class DailySalesMonitoringWorker:
    """Compares daily actuals with targets and flags underperforming entities."""

    def __init__(self, thresholds: Optional[dict[str, float]] = None):
        self.thresholds = self._validate_thresholds(
            thresholds if thresholds is not None else APPROVED_THRESHOLDS
        )

    @staticmethod
    def _validate_thresholds(thresholds: dict[str, float]) -> dict[str, float]:
        required = ("on_track_min", "monitor_min", "warning_min")
        try:
            values = {key: float(thresholds[key]) for key in required}
        except (KeyError, TypeError, ValueError) as exc:
            raise DailySalesMonitoringError(
                "Thresholds must include on_track_min, monitor_min and warning_min."
            ) from exc
        if not (values["on_track_min"] > values["monitor_min"] > values["warning_min"] > 0):
            raise DailySalesMonitoringError(
                "Thresholds must satisfy on_track_min > monitor_min > warning_min > 0."
            )
        return values

    def classify(self, achievement_pct: Optional[float]) -> str:
        if achievement_pct is None:
            return "NO_TARGET"
        if achievement_pct >= self.thresholds["on_track_min"]:
            return "ON_TRACK"
        if achievement_pct >= self.thresholds["monitor_min"]:
            return "MONITOR"
        if achievement_pct >= self.thresholds["warning_min"]:
            return "WARNING"
        return "CRITICAL"

    def summarise(self, monitored: list[dict[str, Any]]) -> dict[str, Any]:
        counts = {status: 0 for status in STATUSES}
        for row in monitored:
            counts[row["status"]] = counts.get(row["status"], 0) + 1
        total_target = sum(
            row["target"] for row in monitored if row["target"] is not None
        )
        total_actual = sum(row["actual"] for row in monitored)
        return {
            "entity_count": len(monitored),
            "total_target": round(total_target, 2) if total_target else None,
            "total_actual": round(total_actual, 2),
            "overall_achievement_pct": (
                round((total_actual / total_target) * 100.0, 2)
                if total_target
                else None
            ),
            "status_counts": counts,
            "underperforming_entities": [
                row["entity_id"]
                for row in monitored
                if row["status"] in ("WARNING", "CRITICAL")
            ],
            "critical_entities": [
                row["entity_id"] for row in monitored if row["status"] == "CRITICAL"
            ],
        }
