# RC02 – Daily Sales Monitoring

Status: DEVELOPMENT

## What exists now

- Specification: `specification/RC02_SPECIFICATION.md`
- Role agent: `core/role_agent.py` (`DailySalesMonitoringRoleAgent`)
- Logical workers (standard library only):
  - RC02-W01 `workers/data_intake.py` – validate source CSV (read-only)
  - RC02-W02 `workers/monitoring.py` – achievement classification (thresholds approved: >=100 ON_TRACK, 90–99 MONITOR, 75–89 WARNING, <75 CRITICAL)
  - RC02-W03 `workers/underperforming.py` – flag WARNING/CRITICAL stores with severity and reason
  - RC02-W04 `workers/reporting.py` – draft reports with source traceability and reliability level
- Configuration:
  - `config/thresholds.json` – approved baseline thresholds
- Tests: `tests/test_rc02.py`

## Lifecycle

Specification -> user initial approval -> worker-agent design/build by this Role/Task Agent -> role testing -> Manager independent review -> user final commissioning approval -> operational monitoring.

## Guardrails

- Source business data is read-only.
- No external communication or financial commitments.
- No default targets; targets must come from RC01 target plan or user input.
- Reports remain DRAFT until Role and Manager review (and user approval where required).
- No production/business data in Git; outputs are gitignored.
