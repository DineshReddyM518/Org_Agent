# RC02 – Daily Sales Monitoring: Specification (v0.1)

Status: DEVELOPMENT

## 1. Purpose

Monitor daily sales performance against targets, identify underperforming stores,
and produce evidence-supported variance analysis with corrective recommendations.

## 2. Scope

### In scope
- Daily sales aggregation per store from source CSV (`LF DB1_Master Sheet Sale.csv`).
- Achievement classification against approved thresholds (>=100 ON_TRACK, 90-99 MONITOR, 75-89 WARNING, <75 CRITICAL).
- Underperforming store identification with severity and reason.
- Daily draft reports with source traceability and reliability classification.
- Integration with RC01 target plans (targets come from RC01 allocation output).

### Out of scope
- Modifying source business data (read-only access only).
- Setting or approving targets (targets come from RC01 or user approval).
- Sending external communications.
- Approving purchases, payments or financial commitments.

## 3. Inputs

- Source: `data/LF DB1_Master Sheet Sale.csv` (daily store sales transactions).
- Required columns: `Billing Date`, `STORE_NAME`, `Quantity`, `MRP VALUE`.
- Targets: Mapping of store name -> target sales value (from RC01 target plan or user input).
- Reporting date: Specific date (YYYY-MM-DD) to monitor.

## 4. Approved Thresholds

| Achievement (% of target) | Status |
|---|---|
| ≥ 100% | ON_TRACK |
| 90% – 99.99% | MONITOR |
| 75% – 89.99% | WARNING |
| < 75% | CRITICAL |

Stored in `config/thresholds.json`; changes require explicit user approval.

## 5. Workers (all logical, on-demand)

| Worker | Responsibility | Key outputs |
|---|---|---|
| RC02-W01 Daily Sales Data Intake | Read source CSV, validate columns/dates/numerics, aggregate per store per day | Validated daily sales records |
| RC02-W02 Daily Sales Monitoring | Compare actuals to targets, compute achievement/variance, classify status | Monitored rows, summary |
| RC02-W03 Underperforming Store Identification | Flag WARNING/CRITICAL stores with severity and reason | Underperforming entity list |
| RC02-W04 Daily Reporting | Build DRAFT reports with source, period, scope, calculation, limitations | Draft daily report (JSON) |

## 6. Workflow

1. Load source CSV (read-only) through W01 and validate.
2. Provide daily targets (from RC01 target plan or user input).
3. Select reporting date; evaluate through W02.
4. Identify underperforming stores through W03.
5. Build draft report through W04; status stays DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW.
6. Worker → Role review → Manager review → user approval where required.

## 7. Governance & Safety

- All consequential outputs require source traceability and reliability classification (GOV-12, GOV-13).
- No external communication, no source data writes, no financial commitments.
- Agents must not invent data, thresholds, approvals or results (GOV-09).
- Audit and approval records are written through Manager/Task Master and the Task Master audit ledger.

## 8. Known Limitations / Open Questions

- Target values must come from RC01 target plan or user input; no default targets.
- Store master data mapping (STORE_NAME to entity ID) is not yet formalized.
- Multiple stores with same name across regions are treated as one entity; needs region disambiguation for production.
- Local model/runtime and vector database are not yet selected (future phase).

## 9. Test Plan

Unit tests for each worker: validation errors (missing columns, invalid dates, non-numeric values), monitoring threshold boundary classification, underperforming identification, report traceability validation, and an end-to-end Role agent flow with dummy data. Run with `python -m unittest discover -v` from `Org_Agent`.
