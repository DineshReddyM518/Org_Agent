# RC03 – Store Performance

Status: DEVELOPMENT

## What exists now

- Specification: `specification/RC03_SPECIFICATION.md`
- Role agent: `core/role_agent.py` (`StorePerformanceRoleAgent`)
- Logical workers (standard library only):
  - RC03-W01 `workers/data_intake.py` – validate sales + stock CSVs (read-only)
  - RC03-W02 `workers/metrics.py` – store-level metrics (sales value, qty, ASP, SOH, ageing)
  - RC03-W03 `workers/ranking.py` – rank stores by sales value, assign performance class
  - RC03-W04 `workers/reporting.py` – draft reports with source traceability and reliability level
- Configuration:
  - `config/thresholds.json` – illustrative thresholds (requires user approval)
- Tests: `tests/test_rc03.py`

## Lifecycle

Specification -> user initial approval -> worker-agent design/build by this Role/Task Agent -> role testing -> Manager independent review -> user final commissioning approval -> operational monitoring.

## Guardrails

- Source business data is read-only.
- No external communication or financial commitments.
- No default thresholds; thresholds must be user-approved before production use.
- Reports remain DRAFT until Role and Manager review (and user approval where required).
- No production/business data in Git; outputs are gitignored.
