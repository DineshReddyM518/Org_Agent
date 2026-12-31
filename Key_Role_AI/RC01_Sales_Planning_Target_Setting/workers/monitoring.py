"""RC01-W03: Monitoring & Variance Analysis.

Classifies actual sales against targets using the user-approved thresholds:
>=100% ON_TRACK, 90-99% MONITOR, 75-89% WARNING, <75% CRITICAL.
Thresholds are configurable only after user approval and are passed in.
"""
from __future__ import annotations

from typing import Any, Optional

APPROVED_THRESHOLDS = {
    "on_track_min": 100.0,
    "monitor_min": 90.0,
    "warning_min": 75.0,
}
STATUSES = ("ON_TRACK", "MONITOR", "WARNING", "CRITICAL", "NO_TARGET")


class MonitoringError(ValueError):
    """Raised when monitoring inputs or thresholds are invalid."""


class MonitoringWorker:
    """Compares actuals with targets and flags underperforming entities."""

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
            raise MonitoringError(
                "Thresholds must include on_track_min, monitor_min and warning_min."
            ) from exc
        if not (values["on_track_min"] > values["monitor_min"] > values["warning_min"] > 0):
            raise MonitoringError(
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

    def monitor(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Each record needs entity_id, target and actual (numeric, non-negative)."""
        results: list[dict[str, Any]] = []
        for record in records:
            entity_id = str(record.get("entity_id", "") or "").strip()
            if not entity_id:
                raise MonitoringError("Every record needs an entity_id.")
            target = self._number(record.get("target", record.get("allocated_target")), "target")
            actual = self._number(record.get("actual"), "actual")
            if target < 0:
                raise MonitoringError(f"Entity {entity_id}: target cannot be negative.")
            if actual < 0:
                raise MonitoringError(f"Entity {entity_id}: actual cannot be negative.")
            if target == 0:
                achievement = None
                variance = actual
            else:
                achievement = (actual / target) * 100.0
                variance = actual - target
            results.append(
                {
                    "entity_id": entity_id,
                    "target": target,
                    "actual": actual,
                    "achievement_pct": round(achievement, 2) if achievement is not None else None,
                    "variance": round(variance, 2),
                    "status": self.classify(achievement),
                }
            )
        return results

    def summarise(self, monitored: list[dict[str, Any]]) -> dict[str, Any]:
        counts = {status: 0 for status in STATUSES}
        for row in monitored:
            counts[row["status"]] = counts.get(row["status"], 0) + 1
        total_target = round(sum(row["target"] for row in monitored), 2)
        total_actual = round(sum(row["actual"] for row in monitored), 2)
        return {
            "entity_count": len(monitored),
            "total_target": total_target,
            "total_actual": total_actual,
            "overall_achievement_pct": (
                round((total_actual / total_target) * 100.0, 2) if total_target else None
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

    @staticmethod
    def _number(value: Any, label: str) -> float:
        if value is None:
            raise MonitoringError(f"{label} is required.")
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise MonitoringError(f"{label} must be numeric.") from exc
        return number
