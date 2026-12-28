PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS agents (
    agent_id TEXT PRIMARY KEY,
    agent_name TEXT NOT NULL,
    agent_type TEXT NOT NULL,
    parent_agent_id TEXT,
    status TEXT NOT NULL DEFAULT 'PLANNED',
    version TEXT NOT NULL DEFAULT '0.1.0',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    notes TEXT,
    FOREIGN KEY(parent_agent_id) REFERENCES agents(agent_id)
);

CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    source TEXT NOT NULL,
    priority TEXT NOT NULL CHECK(priority IN ('P1','P2','P3','P4')),
    status TEXT NOT NULL CHECK(status IN ('NEW','ASSIGNED','IN_PROGRESS','SUBMITTED','ROLE_REVIEWED','MANAGER_REVIEWED','AWAITING_USER_APPROVAL','COMPLETED','REJECTED_REWORK')),
    owner_agent_id TEXT,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    due_at TEXT,
    evidence_reference TEXT,
    reliability_level TEXT,
    FOREIGN KEY(owner_agent_id) REFERENCES agents(agent_id)
);

CREATE TABLE IF NOT EXISTS task_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    old_status TEXT,
    new_status TEXT,
    details_json TEXT NOT NULL DEFAULT '{}',
    occurred_at TEXT NOT NULL,
    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
);

CREATE TABLE IF NOT EXISTS approvals (
    approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_type TEXT NOT NULL,
    subject_id TEXT NOT NULL,
    gate TEXT NOT NULL,
    decision TEXT NOT NULL CHECK(decision IN ('PENDING','APPROVED','REJECTED')),
    decided_by TEXT,
    reason TEXT,
    created_at TEXT NOT NULL,
    decided_at TEXT
);

CREATE TABLE IF NOT EXISTS outputs (
    output_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    output_type TEXT NOT NULL,
    output_location TEXT NOT NULL,
    source_references_json TEXT NOT NULL,
    change_reason TEXT NOT NULL,
    reliability_level TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
);

CREATE TABLE IF NOT EXISTS knowledge_records (
    knowledge_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    content_reference TEXT NOT NULL,
    source_reference TEXT NOT NULL,
    created_by_agent TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('PROPOSED','ROLE_VALIDATED','MANAGER_REVIEWED','APPROVED','REJECTED','SUPERSEDED')),
    version TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_owner ON tasks(owner_agent_id);
CREATE INDEX IF NOT EXISTS idx_task_events_task ON task_events(task_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_status ON knowledge_records(status);
