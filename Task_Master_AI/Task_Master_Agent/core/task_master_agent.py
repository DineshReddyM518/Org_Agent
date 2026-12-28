"""Independent Task Master foundation. No LLM or external tools are connected yet."""
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class Severity(str, Enum):
    P1_CRITICAL = "P1_CRITICAL"
    P2_HIGH = "P2_HIGH"
    P3_MODERATE = "P3_MODERATE"
    P4_NORMAL = "P4_NORMAL"


@dataclass
class Task:
    task_id: str
    title: str
    description: str
    source: str
    priority: str = "P3"
    status: str = "NEW"
    owner_agent_id: Optional[str] = None


class TaskMasterAgent:
    """Task allocator and independent governance monitor."""

    def allocate(self, task: Task, approved_role_agent_id: str) -> Task:
        if not approved_role_agent_id.startswith("RC"):
            raise ValueError("Tasks may only be allocated to approved RC Role/Task Agents.")
        task.owner_agent_id = approved_role_agent_id
        task.status = "ASSIGNED"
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
        return datetime.now(timezone.utc).isoformat()
