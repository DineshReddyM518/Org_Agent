# RC01 – Sales Planning & Target Setting

Status: DEVELOPMENT (initial user approval recorded 2026-12-30; Manager review and user final commissioning approval pending)

## What exists now

- Specification: `specification/RC01_SPECIFICATION.md`
- Role agent: `core/role_agent.py` (`SalesPlanningRoleAgent`)
- Logical workers (standard library only):
  - RC01-W01 `workers/data_intake.py` – validate source CSV (read-only)
  - RC01-W02 `workers/target_allocation.py` – weighted target allocation with explicit user-approved weights
  - RC01-W03 `workers/monitoring.py` – achievement classification (thresholds approved: >=100 ON_TRACK, 90–99 MONITOR, 75–89 WARNING, <75 CRITICAL)
  - RC01-W04 `workers/reporting.py` – draft reports with source traceability and reliability level
- Configuration:
  - `config/thresholds.json` – approved baseline thresholds
  - `config/allocation_weights.example.json` – illustrative weights only, requires user approval before real use
- Tests: `tests/test_rc01.py`

## Lifecycle

Specification -> user initial approval -> worker-agent design/build by this Role/Task Agent -> role testing -> Manager independent review -> user final commissioning approval -> operational monitoring.

## Guardrails

- Source business data is read-only.
- No external communication or financial commitments.
- No default allocation weights; weights must be explicitly approved.
- Reports remain DRAFT until Role and Manager review (and user approval where required).
- No production/business data in Git; outputs are gitignored.
