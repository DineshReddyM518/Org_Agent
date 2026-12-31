# RC03 – Store Performance: Specification (v0.1)

Status: DEVELOPMENT

## 1. Purpose

Analyze store-level performance metrics including sales volume, value, stock
productivity, and underperforming store identification. Produces ranked store
performance with evidence-supported classification.

## 2. Scope

### In scope
- Store-level sales aggregation from `LF DB1_Master Sheet Sale.csv` (value, quantity, transactions, ASP).
- Stock on hand value and ageing from `LF DB1_Master Sheet Soh.csv`.
- Store ranking by total sales value with performance class assignment.
- Underperforming store identification below thresholds.
- Draft reports with source traceability and reliability classification.

### Out of scope
- Modifying source business data (read-only access only).
- Setting or approving store targets.
- Sending external communications.
- Approving store closures or financial commitments.

## 3. Inputs

- Sales: `data/LF DB1_Master Sheet Sale.csv` — required columns: Billing Date, STORE_NAME, Quantity, MRP VALUE.
- Stock: `data/LF DB1_Master Sheet Soh.csv` — required columns: STORE_NAME, ITEM_DESCRIPTION, UNIT_MRP, SOH_QTY, MRP VALUE.
-
## 4. Performance Classification

Performance score = (store sales value / average store sales value) * 100.

| Performance Score | Class |
|---|---|
| ≥ 100% | EXCELLENT |
| 80% – 99.99% | GOOD |
| 60% – 79.99% | AVERAGE |
| 40% – 59.99% | POOR |
| < 40% | UNDERPERFORMING |

Stored in `config/thresholds.json`; changes require explicit user approval.

## 5. Workers (all logical, on-demand)

| Worker | Responsibility | Key outputs |
|---|---|---|
| RC03-W01 Store Data Intake | Read and validate sales + stock CSVs | Validated records |
| RC03-W02 Store Performance Metrics | Compute per-store sales value, qty, ASP, SOH value, ageing | Store metrics |
| RC03-W03 Store Ranking & Comparison | Rank stores by sales value, assign performance class | Ranked stores, scores |
| RC03-W04 Store Performance Reporting | Build DRAFT reports with traceability | Draft report (JSON) |

## 6. Workflow

1. Load sales CSV (read-only) through W01 and validate.
2. Load stock CSV (optional) through W01 and validate.
3. Compute store metrics through W02.
4. Rank stores through W03 with user-approved thresholds.
5. Build draft report through W04; status stays DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW.
6. Worker → Role review → Manager review → user approval where required.

## 7. Governance & Safety

- All consequential outputs require source traceability and reliability classification (GOV-12, GOV-13).
- No external communication, no source data writes, no financial commitments.
- Agents must not invent data, thresholds, approvals or results (GOV-09).
- Audit and approval records are written through Manager/Task Master and the Task Master audit ledger.

## 8. Known Limitations / Open Questions

- Stock data is optional; metrics computed without it will have zero SOH values.
- Store name matching across sales and stock files is exact-string; no fuzzy matching.
- Multiple stores with same name across regions are treated as one entity.
- Thresholds are illustrative only; require user approval before production use.
- Local model/runtime and vector database are not yet selected (future phase).

## 9. Test Plan

Unit tests for each worker: validation errors (missing columns, invalid dates, non-numeric values), metrics computation, ranking and performance class assignment, report traceability validation, and an end-to-end Role agent flow with dummy data. Run with `python -m unittest discover -v` from `Org_Agent`.
