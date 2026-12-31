"""RC02-W03: Underperforming Store Identification.

Identifies stores below threshold and flags them for corrective action.
"""
from __future__ import annotations

from typing import Any


class UnderperformingStoreWorker:
    """Identifies underperforming stores from monitored daily sales."""

    def identify(self, monitored: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Return list of underperforming entities with severity and reason."""
        results: list[dict[str, Any]] = []
        for row in monitored:
            status = row.get("status", "NO_TARGET")
            if status in ("WARNING", "CRITICAL"):
                results.append({
                    "entity_id": row["entity_id"],
                    "entity_name": row.get("entity_name", ""),
                    "target": row.get("target"),
                    "actual": row.get("actual"),
                    "achievement_pct": row.get("achievement_pct"),
                    "variance": row.get("variance"),
                    "status": status,
                    "severity": "CRITICAL" if status == "CRITICAL" else "WARNING",
                    "reason": (
                        f"Achievement {row.get('achievement_pct')}% below {status.lower()} threshold"
                        if row.get("achievement_pct") is not None
                        else "No target set for the day"
                    ),
                })
        return results
