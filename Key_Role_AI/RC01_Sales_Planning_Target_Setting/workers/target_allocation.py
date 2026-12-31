"""RC01-W02: Target Allocation.

Allocates a total target across entities (stores, categories, regions, etc.) at
one hierarchy level, using the approved allocation factors and user-approved
weights. No default weights are baked in; weights must be supplied explicitly.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from .data_intake import FACTOR_FIELDS


class TargetAllocationError(ValueError):
    """Raised when target allocation inputs are invalid."""


class TargetAllocationWorker:
    """Proportional weighted target allocation at a single hierarchy level."""

    def allocate(
        self,
        total_target: float,
        records: list[dict[str, Any]],
        weights: dict[str, float],
    ) -> list[dict[str, Any]]:
        total = self._validate_total(total_target)
        if not records:
            raise TargetAllocationError("At least one record is required.")
        validated_weights = self._validate_weights(weights)

        scored: list[dict[str, Any]] = []
        for record in records:
            entity_id = str(record.get("entity_id", "") or "").strip()
            if not entity_id:
                raise TargetAllocationError("Every record needs an entity_id.")
            score = 0.0
            for field, weight in validated_weights.items():
                value = record.get(field, 0.0)
                try:
                    numeric = float(value)
                except (TypeError, ValueError) as exc:
                    raise TargetAllocationError(
                        f"Entity {entity_id}: factor '{field}' must be numeric."
                    ) from exc
                if numeric < 0:
                    raise TargetAllocationError(
                        f"Entity {entity_id}: factor '{field}' cannot be negative."
                    )
                score += weight * numeric
            scored.append({**record, "weighted_score": score})
        total_score = sum(item["weighted_score"] for item in scored)
        if total_score <= 0:
            raise TargetAllocationError(
                "Total weighted score is zero; check weights and factor values."
            )
        for item in scored:
            item["target_share"] = item["weighted_score"] / total_score
            item["allocated_target"] = self._round_money(total * item["target_share"])
        self._reconcile_rounding(scored, self._to_decimal(total))
        return scored

    @staticmethod
    def _validate_total(total_target: float) -> float:
        try:
            total = float(total_target)
        except (TypeError, ValueError) as exc:
            raise TargetAllocationError("Total target must be numeric.") from exc
        if total <= 0:
            raise TargetAllocationError("Total target must be greater than zero.")
        return total

    @staticmethod
    def _validate_weights(weights: dict[str, float]) -> dict[str, float]:
        if not isinstance(weights, dict) or not weights:
            raise TargetAllocationError("Allocation weights must be provided.")
        validated: dict[str, float] = {}
        for field, weight in weights.items():
            if field not in FACTOR_FIELDS:
                raise TargetAllocationError(
                    f"Unknown allocation factor '{field}'. Allowed factors: "
                    f"{', '.join(FACTOR_FIELDS)}."
                )
            try:
                value = float(weight)
            except (TypeError, ValueError) as exc:
                raise TargetAllocationError(
                    f"Weight for '{field}' must be numeric."
                ) from exc
            if value < 0:
                raise TargetAllocationError(f"Weight for '{field}' cannot be negative.")
            validated[field] = value
        if sum(validated.values()) <= 0:
            raise TargetAllocationError("At least one weight must be greater than zero.")
        return validated

    @staticmethod
    def _to_decimal(value: float) -> Decimal:
        try:
            return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except InvalidOperation as exc:
            raise TargetAllocationError("Total target is invalid.") from exc

    @staticmethod
    def _round_money(value: Decimal) -> Decimal:
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _reconcile_rounding(
        self, scored: list[dict[str, Any]], total: Decimal
    ) -> None:
        allocated = sum(item["allocated_target"] for item in scored)
        difference = total - allocated
        if difference == 0:
            return
        # Apply the rounding remainder to the largest allocation for determinism.
        largest = max(scored, key=lambda item: item["allocated_target"])
        largest["allocated_target"] += difference
        if largest["allocated_target"] < 0:
            largest["allocated_target"] = Decimal("0.00")
