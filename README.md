# Org_Agent – Local-First Agent Organisation

**Project root intended for:** `C:\Users\hrsjp\Downloads\Git\AI Agent\Org_Agent`

## Current build stage

This starter kit establishes the local project structure, governance baseline, SQLite task/agent registry, and separate Manager / Task Master application boundaries. It is **not yet an autonomous GenAI agent platform**. Model integration, tool execution, dashboard/chat/file-upload interfaces, Databricks integration, vector search and production deployment will be developed in later stages after the foundation is tested.

## Design principles

- Local-first and lightweight; Python standard library only in this foundation.
- Manager Agent and Task Master are peer-level services under your direct authority. Task Master is not inside Manager's folder and is not subordinate to Manager.
- Task Master has a separate governance audit ledger and direct escalation channel design.
- Business source data is read-only to agents. Agents may create outputs in designated output areas.
- All consequential outputs require source traceability and reliability classification.
- New Role/Task Agents require your initial approval before development and your final approval before operational commissioning.
- Role/Task Agents are numbered sequentially: RC01, RC02, … RC12, then RC13 onwards.
- Do not put business data, credentials, local databases, logs, model files or personal information in Git.

## Initial folder layout

- `Manager_AI/` – Manager Agent and six logical worker capabilities.
- `Task_Master_AI/` – independent Task Master, task allocation, fallback execution and protected audit ledger.
- `Key_Role_AI/` – RC01–RC12 placeholders. Development is commissioned sequentially, starting with RC01 after the foundation is accepted.
- `Shared_Core/` – common policy files, SQLite schema, source registry templates and shared interfaces.
- `docs/` – discovery decisions and development log.
- `scripts/` – setup and database initialization utilities.
- `tests/` – lightweight tests.

## Requirements

- Windows 11
- Python 3.10 or newer (3.11+ recommended)
- Git for Windows (optional for local run, required for Git version control)
- No GPU or paid API is required for this foundation.

## First local setup

1. Extract the downloaded `Org_Agent` folder to:
   `C:\Users\hrsjp\Downloads\Git\AI Agent\Org_Agent`
2. Open PowerShell in that folder.
3. Run:
   ```powershell
   python --version
   python scripts\initialize_database.py
   python scripts\health_check.py
   python -m unittest discover -s tests -v
   ```
4. If all checks pass, initialise Git (only if this folder is not already a repository):
   ```powershell
   git init
   git status
   ```
5. Review `.gitignore` before adding or committing files. Never force-add ignored data, credentials or databases.

## Important limitation at this stage

The current role controls are application-level controls, not a hardened security boundary against a person with full Windows account access. Hash-chained audit events make accidental or unauthorised record changes detectable, but a local administrator could still replace the files. Stronger isolation (separate Windows service accounts, file ACLs, backups and external audit checkpoints) will be designed before production use.
