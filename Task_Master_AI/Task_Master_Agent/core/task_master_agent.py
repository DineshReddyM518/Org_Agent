"""Independent Task Master foundation. No LLM or external tools are connected yet."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from Shared_Core.validation import validate_role_id


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Severity(str, Enum):
    """Severity levels aligned with the P1–P4 task priorities in task_lifecycle.json."""

    P1_CRITICAL = "P1"
    P2_HIGH = "P2"
    P3_NORMAL = "P3"
    P4_LOW = "P4"


VALID_PRIORITIES = tuple(level.value for level in Severity)


@dataclass
class Task:
    task_id: str
    title: str
    description: str
    source: str
    priority: str = "P3"
    status: str = "NEW"
    owner_agent_id: Optional[str] = None
    created_by: str = "TASK_MASTER"
    created_at: str = field(default_factory=_utc_now)
    updated_at: str = field(default_factory=_utc_now)
    due_at: Optional[str] = None
    evidence_reference: Optional[str] = None
    reliability_level: Optional[str] = None


class TaskMasterAgent:
    """Task allocator and independent governance monitor."""

    def __init__(
        self,
        approved_role_ids: Optional[tuple[str, ...]] = None,
        repository=None,
        audit_ledger=None,
    ):
        self._approved_role_ids = (
            set(approved_role_ids) if approved_role_ids is not None else None
        )
        self._repository = repository
        self._audit_ledger = audit_ledger

    def allocate(self, task: Task, approved_role_agent_id: str) -> Task:
        validate_role_id(approved_role_agent_id)
        if task.priority not in VALID_PRIORITIES:
            raise ValueError(f"Priority must be one of {VALID_PRIORITIES}.")
        if (
            self._approved_role_ids is not None
            and approved_role_agent_id not in self._approved_role_ids
        ):
            raise ValueError(
                "Tasks may only be allocated to approved RC Role/Task Agents."
            )
        if self._repository is not None:
            if self._repository.get_agent(approved_role_agent_id) is None:
                raise ValueError(
                    f"Agent {approved_role_agent_id} is not registered; "
                    "register and approve it before allocation."
                )
            if self._repository.get_task(task.task_id) is None:
                self._repository.create_task(
                    task_id=task.task_id,
                    title=task.title,
                    description=task.description,
                    source=task.source,
                    priority=task.priority,
                    created_by=task.created_by,
                    due_at=task.due_at,
                    evidence_reference=task.evidence_reference,
                    reliability_level=task.reliability_level,
                )
            self._repository.assign_task(
                task.task_id,
                approved_role_agent_id,
                actor_id=task.created_by,
            )
        task.owner_agent_id = approved_role_agent_id
        task.status = "ASSIGNED"
        task.updated_at = _utc_now()
        if self._audit_ledger is not None:
            self._audit_ledger.append(
                "TASK_MASTER",
                "TASK_ALLOCATED",
                {
                    "task_id": task.task_id,
                    "owner_agent_id": approved_role_agent_id,
                    "priority": task.priority,
                    "source": task.source,
                    "status": task.status,
                },
            )
        return task

    def classify_severity(self, context: str, impact: str, evidence: str) -> Severity:
        """Deliberately does not guess severity: require a reviewed policy decision.

        The full context-based severity matrix is to be implemented during the
        governance-engine phase. This method returns no automatic suspension decision.
        """
        if not context.strip() or not impact.strip() or not evidence.strip():
            raise ValueError("Context, impact and evidence are required before severity review.")
        raise NotImplementedError(
            "Context-based severity rules require user-approved thresholds; do not infer severity."
        )

    @staticmethod
    def utc_timestamp() -> str:
        return _utc_now()
