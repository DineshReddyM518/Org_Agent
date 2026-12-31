"""SQLite repository layer for the Org Agent foundation.

All database access for the foundation goes through this module. The Manager
Agent and Task Master use an optional Repository instance so they keep working
in memory during unit tests while persisting to SQLite in real runs.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "Shared_Core" / "data" / "org_agent.db"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")
REGISTRY_PATH = ROOT / "Shared_Core" / "governance" / "role_agent_registry.json"

TASK_PRIORITIES = ("P1", "P2", "P3", "P4")
TASK_STATUSES = (
    "NEW",
    "ASSIGNED",
    "IN_PROGRESS",
    "SUBMITTED",
    "ROLE_REVIEWED",
    "MANAGER_REVIEWED",
    "AWAITING_USER_APPROVAL",
    "COMPLETED",
    "REJECTED_REWORK",
)
ALLOWED_TRANSITIONS = {
    "NEW": {"ASSIGNED"},
    "ASSIGNED": {"IN_PROGRESS"},
    "IN_PROGRESS": {"SUBMITTED"},
    "SUBMITTED": {"ROLE_REVIEWED", "REJECTED_REWORK"},
    "ROLE_REVIEWED": {"MANAGER_REVIEWED", "REJECTED_REWORK"},
    "MANAGER_REVIEWED": {"AWAITING_USER_APPROVAL", "COMPLETED", "REJECTED_REWORK"},
    "AWAITING_USER_APPROVAL": {"COMPLETED", "REJECTED_REWORK"},
    "REJECTED_REWORK": {"IN_PROGRESS"},
    "COMPLETED": set(),
}
KNOWLEDGE_STATUSES = (
    "PROPOSED",
    "ROLE_VALIDATED",
    "MANAGER_REVIEWED",
    "APPROVED",
    "REJECTED",
    "SUPERSEDED",
)
RELIABILITY_LEVELS = (
    "VERIFIED",
    "HIGH_CONFIDENCE",
    "MEDIUM_CONFIDENCE",
    "LOW_CONFIDENCE",
    "UNVERIFIABLE",
)
DECISIONS = ("PENDING", "APPROVED", "REJECTED")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[dict[str, Any]]:
    return dict(row) if row is not None else None


class Repository:
    """Thin, explicit SQLite repository for agents, tasks, approvals and outputs."""

    def __init__(self, db_path: Path | str = DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.connection.commit()

    # ------------------------------------------------------------------ lifecycle
    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "Repository":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    # ------------------------------------------------------------------ agents
    def seed_role_registry(
        self, registry_path: Path | str = REGISTRY_PATH
    ) -> list[str]:
        """Insert the RC roles from the approved registry if they are not present.

        Existing rows (including their status) are left untouched. Returns the
        list of newly inserted role IDs.
        """
        registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))
        now = utc_now()
        inserted: list[str] = []
        with self.connection:
            for role_id, role_name in registry["development_order"]:
                cursor = self.connection.execute(
                    """
                    INSERT OR IGNORE INTO agents
                        (agent_id, agent_name, agent_type, parent_agent_id,
                         status, version, created_at, updated_at)
                    VALUES (?, ?, 'ROLE_TASK_AGENT', NULL, 'PLANNED', '0.1.0', ?, ?)
                    """,
                    (role_id, role_name, now, now),
                )
                if cursor.rowcount:
                    inserted.append(role_id)
        return inserted

    def register_agent(
        self,
        agent_id: str,
        agent_name: str,
        agent_type: str,
        parent_agent_id: Optional[str] = None,
        status: str = "PLANNED",
        notes: Optional[str] = None,
    ) -> dict[str, Any]:
        if not agent_id.strip() or not agent_name.strip():
            raise ValueError("Agent ID and agent name are required.")
        now = utc_now()
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO agents
                    (agent_id, agent_name, agent_type, parent_agent_id,
                     status, version, created_at, updated_at, notes)
                VALUES (?, ?, ?, ?, ?, '0.1.0', ?, ?, ?)
                ON CONFLICT(agent_id) DO UPDATE SET
                    agent_name = excluded.agent_name,
                    agent_type = excluded.agent_type,
                    parent_agent_id = excluded.parent_agent_id,
                    status = excluded.status,
                    updated_at = excluded.updated_at,
                    notes = COALESCE(excluded.notes, agents.notes)
                """,
                (agent_id, agent_name.strip(), agent_type, parent_agent_id, status, now, now, notes),
            )
        return self.get_agent(agent_id)  # type: ignore[return-value]

    def get_agent(self, agent_id: str) -> Optional[dict[str, Any]]:
        row = self.connection.execute(
            "SELECT * FROM agents WHERE agent_id = ?", (agent_id,)
        ).fetchone()
        return _row_to_dict(row)

    def list_agents(self) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT * FROM agents ORDER BY agent_id"
        ).fetchall()
        return [dict(row) for row in rows]

    def set_agent_status(
        self, agent_id: str, status: str, notes: Optional[str] = None
    ) -> dict[str, Any]:
        if not status.strip():
            raise ValueError("Agent status is required.")
        with self.connection:
            cursor = self.connection.execute(
                """
                UPDATE agents
                   SET status = ?, updated_at = ?, notes = COALESCE(?, notes)
                 WHERE agent_id = ?
                """,
                (status, utc_now(), notes, agent_id),
            )
            if not cursor.rowcount:
                raise KeyError(f"Unknown agent: {agent_id}")
        return self.get_agent(agent_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------ tasks
    def create_task(
        self,
        task_id: str,
        title: str,
        description: str,
        source: str,
        priority: str = "P3",
        created_by: str = "TASK_MASTER",
        owner_agent_id: Optional[str] = None,
        due_at: Optional[str] = None,
        evidence_reference: Optional[str] = None,
        reliability_level: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        if not task_id.strip() or not title.strip() or not description.strip():
            raise ValueError("Task ID, title and description are required.")
        if not source.strip() or not created_by.strip():
            raise ValueError("Task source and creator are required.")
        if priority not in TASK_PRIORITIES:
            raise ValueError(f"Priority must be one of {TASK_PRIORITIES}.")
        if owner_agent_id is not None and self.get_agent(owner_agent_id) is None:
            raise ValueError(f"Owner agent {owner_agent_id} is not registered.")
        if reliability_level is not None and reliability_level not in RELIABILITY_LEVELS:
            raise ValueError(f"Unknown reliability level: {reliability_level}")
        now = utc_now()
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO tasks
                    (task_id, title, description, source, priority, status,
                     owner_agent_id, created_by, created_at, updated_at, due_at,
                     evidence_reference, reliability_level)
                VALUES (?, ?, ?, ?, ?, 'NEW', ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    title.strip(),
                    description.strip(),
                    source,
                    priority,
                    owner_agent_id,
                    created_by,
                    now,
                    now,
                    due_at,
                    evidence_reference,
                    reliability_level,
                ),
            )
            self._insert_task_event(
                task_id, created_by, "TASK_CREATED", None, "NEW", details or {}
            )
        return self.get_task(task_id)  # type: ignore[return-value]

    def get_task(self, task_id: str) -> Optional[dict[str, Any]]:
        row = self.connection.execute(
            "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        return _row_to_dict(row)

    def list_tasks(
        self,
        status: Optional[str] = None,
        owner_agent_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        if owner_agent_id is not None:
            clauses.append("owner_agent_id = ?")
            params.append(owner_agent_id)
        query = "SELECT * FROM tasks"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY created_at, task_id"
        rows = self.connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def assign_task(
        self,
        task_id: str,
        owner_agent_id: str,
        actor_id: str = "TASK_MASTER",
        details: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        task = self.get_task(task_id)
        if task is None:
            raise KeyError(f"Unknown task: {task_id}")
        if task["status"] != "NEW":
            raise ValueError("Only a NEW task can be assigned.")
        if self.get_agent(owner_agent_id) is None:
            raise ValueError(f"Owner agent {owner_agent_id} is not registered.")
        with self.connection:
            self.connection.execute(
                """
                UPDATE tasks
                   SET owner_agent_id = ?, status = 'ASSIGNED', updated_at = ?
                 WHERE task_id = ?
                """,
                (owner_agent_id, utc_now(), task_id),
            )
            self._insert_task_event(
                task_id,
                actor_id,
                "TASK_ASSIGNED",
                "NEW",
                "ASSIGNED",
                {"owner_agent_id": owner_agent_id, **(details or {})},
            )
        return self.get_task(task_id)  # type: ignore[return-value]

    def update_task_status(
        self,
        task_id: str,
        new_status: str,
        actor_id: str,
        details: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        task = self.get_task(task_id)
        if task is None:
            raise KeyError(f"Unknown task: {task_id}")
        if new_status not in TASK_STATUSES:
            raise ValueError(f"Unknown task status: {new_status}")
        old_status = task["status"]
        if new_status == old_status:
            raise ValueError(f"Task {task_id} is already {old_status}.")
        if new_status not in ALLOWED_TRANSITIONS[old_status]:
            raise ValueError(
                f"Invalid transition {old_status} -> {new_status} for task {task_id}."
            )
        with self.connection:
            self.connection.execute(
                "UPDATE tasks SET status = ?, updated_at = ? WHERE task_id = ?",
                (new_status, utc_now(), task_id),
            )
            self._insert_task_event(
                task_id, actor_id, "STATUS_CHANGED", old_status, new_status, details or {}
            )
        return self.get_task(task_id)  # type: ignore[return-value]

    def get_task_events(self, task_id: str) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT * FROM task_events WHERE task_id = ? ORDER BY event_id",
            (task_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def _insert_task_event(
        self,
        task_id: str,
        actor_id: str,
        event_type: str,
        old_status: Optional[str],
        new_status: Optional[str],
        details: dict[str, Any],
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO task_events
                (task_id, actor_id, event_type, old_status, new_status,
                 details_json, occurred_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                actor_id,
                event_type,
                old_status,
                new_status,
                json.dumps(details, sort_keys=True, ensure_ascii=False),
                utc_now(),
            ),
        )

    # ------------------------------------------------------------------ approvals
    def create_approval(
        self, subject_type: str, subject_id: str, gate: str
    ) -> dict[str, Any]:
        if not subject_type.strip() or not subject_id.strip() or not gate.strip():
            raise ValueError("Approval subject and gate are required.")
        with self.connection:
            cursor = self.connection.execute(
                """
                INSERT INTO approvals
                    (subject_type, subject_id, gate, decision, created_at)
                VALUES (?, ?, ?, 'PENDING', ?)
                """,
                (subject_type, subject_id, gate, utc_now()),
            )
        return self.get_approval(cursor.lastrowid)  # type: ignore[arg-type]

    def get_approval(self, approval_id: int) -> Optional[dict[str, Any]]:
        row = self.connection.execute(
            "SELECT * FROM approvals WHERE approval_id = ?", (approval_id,)
        ).fetchone()
        return _row_to_dict(row)

    def decide_approval(
        self,
        approval_id: int,
        decision: str,
        decided_by: str,
        reason: Optional[str] = None,
    ) -> dict[str, Any]:
        if decision not in ("APPROVED", "REJECTED"):
            raise ValueError("Decision must be APPROVED or REJECTED.")
        if not decided_by.strip():
            raise ValueError("decided_by is required.")
        approval = self.get_approval(approval_id)
        if approval is None:
            raise KeyError(f"Unknown approval: {approval_id}")
        if approval["decision"] != "PENDING":
            raise ValueError(f"Approval {approval_id} is already {approval['decision']}.")
        with self.connection:
            self.connection.execute(
                """
                UPDATE approvals
                   SET decision = ?, decided_by = ?, reason = ?, decided_at = ?
                 WHERE approval_id = ?
                """,
                (decision, decided_by, reason, utc_now(), approval_id),
            )
        return self.get_approval(approval_id)  # type: ignore[return-value]

    def list_pending_approvals(self) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT * FROM approvals WHERE decision = 'PENDING' ORDER BY approval_id"
        ).fetchall()
        return [dict(row) for row in rows]

    # ------------------------------------------------------------------ outputs
    def add_output(
        self,
        output_id: str,
        task_id: str,
        agent_id: str,
        output_type: str,
        output_location: str,
        source_references: list[str],
        change_reason: str,
        reliability_level: str,
    ) -> dict[str, Any]:
        if self.get_task(task_id) is None:
            raise KeyError(f"Unknown task: {task_id}")
        if reliability_level not in RELIABILITY_LEVELS:
            raise ValueError(f"Unknown reliability level: {reliability_level}")
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO outputs
                    (output_id, task_id, agent_id, output_type, output_location,
                     source_references_json, change_reason, reliability_level, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    output_id,
                    task_id,
                    agent_id,
                    output_type,
                    output_location,
                    json.dumps(source_references, ensure_ascii=False),
                    change_reason,
                    reliability_level,
                    utc_now(),
                ),
            )
        row = self.connection.execute(
            "SELECT * FROM outputs WHERE output_id = ?", (output_id,)
        ).fetchone()
        return dict(row)

    # ------------------------------------------------------------------ knowledge
    def add_knowledge_record(
        self,
        knowledge_id: str,
        title: str,
        category: str,
        content_reference: str,
        source_reference: str,
        created_by_agent: str,
        version: str = "0.1.0",
        status: str = "PROPOSED",
    ) -> dict[str, Any]:
        if status not in KNOWLEDGE_STATUSES:
            raise ValueError(f"Unknown knowledge status: {status}")
        now = utc_now()
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO knowledge_records
                    (knowledge_id, title, category, content_reference, source_reference,
                     created_by_agent, status, version, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    knowledge_id,
                    title,
                    category,
                    content_reference,
                    source_reference,
                    created_by_agent,
                    status,
                    version,
                    now,
                    now,
                ),
            )
        row = self.connection.execute(
            "SELECT * FROM knowledge_records WHERE knowledge_id = ?", (knowledge_id,)
        ).fetchone()
        return dict(row)
