# RC01 – Sales Planning & Target Setting: Specification (v0.1)

Status: DEVELOPMENT (initial user approval recorded on 2026-12-30; Manager review and user final commissioning pending)

## 1. Purpose

Set sales targets across the approved hierarchy and monitor actual performance against them with evidence-supported variance analysis and corrective recommendations.

## 2. Scope

### In scope
- Annual, concept, monthly, category, region/area, store, weekly and daily target hierarchy.
- Target allocation using approved factors: prior-year sales, recent 3–6 month trends, store location/potential, category contribution, growth opportunity, seasonality, stock and manpower capacity.
- KPI definition: sales value, quantity, ASP, UPT, ATV, conversion, category contribution, store productivity.
- Daily / weekly / monthly / YTD monitoring and variance analysis.
- Underperforming store identification, evidence-supported root-cause analysis, corrective recommendations and follow-up.
- Draft reports with source traceability and reliability classification.

### Out of scope
- Modifying source business data (read-only access only).
- Sending external communications (WhatsApp is read-only; no automated sending).
- Approving purchases, payments or financial commitments.
- Publishing permanent policy or threshold changes without user approval.

## 3. Inputs (per user discovery)

Available data categories: daily store sales/quantity; SKU/category sales; stock availability/ageing; store opening dates/operating days; employee attendance/manpower; historical targets/actuals. Historical scope: January 2025 – December 2026 (verify completeness before use).

Not currently available (optional later): transaction count/bill value; footfall/conversion; promotions/festivals/seasonal sales; store location/potential. Where data is missing, mark UNKNOWN / UNVERIFIED rather than estimate.

Source-of-truth register: `Shared_Core/data_sources/source_of_truth_register_template.json` must be populated and approved per data category before production processing.

## 4. Target hierarchy & allocation

- Hierarchy levels: annual → concept → monthly → category → region/area → store → weekly → daily.
- Allocation is performed level by level with `TargetAllocationWorker.allocate(total_target, records, weights)`.
- Every factor used must come from the approved factor list. Weights have no built-in defaults and must be supplied from a user-approved configuration (see `config/allocation_weights.example.json`, which is illustrative only).
- Allocated targets are rounded to 2 decimals and reconciled so the sum equals the total target exactly.
- Every allocation must record: input source, period, entity scope, weights, calculation, and output reference.

## 5. Approved thresholds

| Achievement (% of target) | Status |
|---|---|
| ≥ 100% | ON_TRACK |
| 90% – 99.99% | MONITOR |
| 75% – 89.99% | WARNING |
| < 75% | CRITICAL |

Stored in `config/thresholds.json`; changes require explicit user approval.

## 6. Workers (all logical, on-demand)

| Worker | Responsibility | Key outputs |
|---|---|---|
| RC01-W01 Data Intake & Validation | Read source CSV, validate required fields, numeric values, duplicates and negatives; never modify source | Validated records |
| RC01-W02 Target Allocation | Allocate total target across one hierarchy level using approved factors and user-approved weights, exact rounding reconciliation | Target plan per entity |
| RC01-W03 Monitoring & Variance | Compare actuals to targets, compute achievement and variance, classify status, flag WARNING/CRITICAL entities | Monitored rows, summary, underperforming list |
| RC01-W04 Reporting & Traceability | Build DRAFT reports with source, period, scope, calculation, limitations, validation status and reliability level | Draft report (JSON) |

## 7. Workflow

1. Load source CSV (read-only) through W01 and validate.
2. Build target plan through W02 with user-approved weights.
3. Receive actuals; evaluate through W03.
4. Build draft report through W04; status stays DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW.
5. Worker → Role review → Manager review → user approval where required.

## 8. Governance & safety

- All consequential outputs require source traceability and reliability classification (GOV-12, GOV-13).
- No external communication, no source data writes, no financial commitments.
- Agents must not invent data, thresholds, approvals or results (GOV-09).
- Audit and approval records are written through Manager/Task Master and the Task Master audit ledger.

## 9. Known limitations / open questions

- Real data file formats and source locations are not yet documented; the starter CSV format used by W01 is generic (entity_id, prior_year_sales, plus optional factor columns).
- Allocation weights require user approval; only an illustrative example is included.
- Category/concept/region mappings and store master data are not yet provided.
- Footfall, conversion and promotion data are unavailable for launch.
- Local model/runtime and vector database are not yet selected (future phase).
- Source-of-truth priority register still needs to be populated and approved.

## 10. Test plan

Unit tests for each worker: validation errors (missing columns, duplicates, negatives, non-numeric), allocation exact-sum and proportional behaviour, weight validation, threshold boundary classification, report traceability validation, and an end-to-end Role agent flow with dummy data. Run with `python -m unittest discover -v` from `Org_Agent`.
