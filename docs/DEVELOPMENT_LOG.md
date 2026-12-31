# Development Log

## 0.1.0 – Foundation scaffold
- Created local-first folder architecture.
- Added governance baseline GOV-01 through GOV-14.
- Added task lifecycle, priority and knowledge status configuration.
- Added SQLite schema for agents, tasks, task events, approvals, outputs and knowledge records.
- Added minimal Manager proposal/approval state machine.
- Added Task Master task allocation skeleton.
- Added Task Master hash-chained audit ledger skeleton.
- Added RC01–RC12 placeholders; no role has been commissioned or built.
- No LLM, autonomous tool execution, external integration or production permissions are enabled.

## 0.1.1 – Foundation fixes
- Added strict RCnn role-ID validation shared by Manager and Task Master.
- Added a SQLite repository layer (agents, tasks, task events, approvals, outputs, knowledge records).
- Manager role-proposal status changes and Task Master task allocations persist to SQLite when a repository is supplied.
- Database initialization now seeds RC01–RC12 into the `agents` table (status PLANNED).
- Added repository and validation tests (12 tests total).
- Aligned the Task model with the schema fields (creator, timestamps, due date, evidence, reliability).
- Unified Task Master severity codes with P1–P4 priorities.
- Hardened the audit ledger with exclusive file locking, tail reads and durable writes.
- Manager role transitions and Task Master allocations now write to the audit ledger; Manager user decisions are recorded in the approvals table.
- Added validation, persistence, concurrency and audit tests (15 tests total).

## 0.1.2 – RC01 development started
- Recorded RC01 initial user approval and moved RC01 to DEVELOPMENT through Manager (persisted in SQLite, approvals and audit ledger).
- Added RC01 specification (`Key_Role_AI/RC01_Sales_Planning_Target_Setting/specification/RC01_SPECIFICATION.md`).
- Added RC01 role agent and four standard-library workers (intake, target allocation, monitoring, reporting).
- Added approved thresholds config and an illustrative allocation-weights example requiring user approval.
- Added RC01 worker and end-to-end tests (`tests/test_rc01.py`).
