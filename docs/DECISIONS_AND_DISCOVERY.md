# Discovery Decisions and Architecture Baseline

## Confirmed organisation model

- User is first and final gatekeeper.
- Manager Agent and Task Master are independent peer services reporting directly to the user.
- Task Master is the second gatekeeper, has no subordinate Worker Agents in the approved design, and is not inside Manager's organisational folder.
- Manager has six logical on-demand worker capabilities: architecture/development, performance/monitoring, quality/validation, governance/compliance, knowledge/learning, reporting/decision support.
- Task Master allocates work to approved Role/Task Agents, monitors tasks and Manager governance, can take over eligible fallback work, and escalates Manager governance violations directly to the user.
- Manager develops and controls Role/Task Agents sequentially. Each Role/Task Agent builds its own Worker Agents after user approval.
- First planned Role/Task Agent is RC01 – Sales Planning & Target Setting; then RC02 through RC12. Future roles continue RC13 onwards.
- All Role/Task Agents can coordinate and assign internal supporting tasks to each other within approved scope.

## Role/Task Agent development lifecycle

1. Task Master registers and routes new work to Manager.
2. Manager determines whether an existing role can own it or a new role is needed.
3. Manager submits new role proposal; user gives initial approval.
4. The Role/Task Agent designs, builds and tests its Worker Agent workforce.
5. Role/Task Agent submits completed workflow to Manager.
6. Manager independently reviews and validates it.
7. Manager submits its review to the user.
8. User gives final commissioning approval.
9. Manager marks the role operational and starts the next role in sequence.

## Daily business operating cycle

Morning data collection -> identify sales/stock/manpower/operational gaps -> allocate follow-up tasks -> monitor action completion -> evening review/reporting -> next cycle.

## Existing systems

- `Retail_Data_SJPL`: existing system with 3 Worker Agents; detailed functions not yet documented.
- `REPORTING_DATA`: existing employee-to-management daily operational reporting application. It collects WhatsApp-streamed/raw inputs such as attendance, payroll inputs, sales, stock counts/requirements, display photos, employee additions/removals and area-wise updates. Three existing Worker Agents: W1 collects/processes task-required information, stores it, maps data to stores, prepares data and generates historical analysis/forecasts; W2 maintains employee activities, upcoming tasks, deadlines, scheduled processes and pipeline execution records in a recurring cycle; W3 checks W1/W2 outputs, identifies gaps, completes missing work within scope and submits verified results to the functional Role/Task Agent. Exact implementation details of each worker remain to be confirmed.
- Existing Azure Databricks pipeline and dashboard workflow; details and connectors to be inventoried during build.

## RC01 discovery captured

- Target hierarchy: annual, concept, monthly, category, region/area, store, weekly, daily.
- Allocation factors: prior-year sales, recent 3–6 month trends, store location/potential, category contribution, growth opportunity, seasonality, stock and manpower capacity.
- Historical scope specified by user: January 2025 to December 2026 (24 months; confirm completeness of December 2026 data before use).
- KPIs: sales value, quantity, ASP, UPT, ATV, conversion, category contribution and store productivity.
- Monitoring: daily, weekly, monthly and YTD; variance analysis, underperforming-store identification, evidence-supported root-cause analysis, corrective recommendations and follow-up.
- Initial thresholds: >=100% on track; 90–99% monitor; 75–89% warning; <75% critical. Configurable only after user approval.
- Corrective action plan: identify store/gap; investigate; evidence-supported causes; store-specific plan; owners/deadlines; Role review; Manager review and escalation; track results. Review daily, weekly and monthly.
- Ten data categories: available: daily store sales/qty; SKU/category sales; stock availability/ageing; store opening dates/operating days; employee attendance/manpower; historical targets/actuals. Not currently available: transaction count/bill value; footfall/conversion; promotions/festivals/seasonal sales; store location/potential. User may try to obtain some later; optional improvement inputs, not a launch blocker.
- Current data is distributed across Excel/CSV, local systems and multiple locations; some data is loaded into databases and processed through existing pipelines. Exact location/source precedence remains to be documented.
- Data source selection recommendation (compare all sources, follow a user-approved priority register, log conflicts and escalate unresolved discrepancies) was proposed but not explicitly accepted as a detailed precedence policy. GOV-14 source register itself was approved.

## Hardware and cost constraints

- Start on one Windows 11 laptop: Intel Core i3, 8 GB RAM (previously provided).
- Keep CPU/RAM/GPU use low; use free/open-source software wherever practical.
- Develop locally and version code in Git. Add laptops later without redesign where possible.
- Use light, sequential/on-demand workers rather than running many models simultaneously.

## Interaction channels

- Chat interface
- Management dashboard
- Manual file upload

Data ingestion modes (event-driven, scheduled, manual) will be selected according to each dataset and defined during implementation.

## Task and review governance

- Task entry sources: user, Manager planning, Role/Task Agent requests, scheduled tasks, data triggers, communication/file inputs, Task Master governance monitoring.
- Priorities: P1 Critical, P2 High, P3 Normal, P4 Low.
- Lifecycle: New -> Assigned -> In Progress -> Submitted -> Role Reviewed -> Manager Reviewed -> Awaiting User Approval (when required) -> Completed; Rejected/Rework is also supported.
- Review: Worker -> Role -> Manager -> user when approval is required.
- Reporting: morning priority report, evening business summary, immediate critical alerts, pending approvals, weekly/monthly/annual reviews.

## Knowledge system

- Shared GenAI vector knowledge system with role-specific knowledge bases.
- Categories: SOPs/policies; historical decisions; completed workflows; mistakes/corrective actions; approved reports/insights; R&R/KRA/KPI; lessons and improvements.
- Structured operational facts, tasks, approvals and authoritative records remain in SQL; vector store is for semantic retrieval with source references.
- Knowledge statuses: Proposed, Role Validated, Manager Reviewed, Approved, Rejected, Superseded.
- New knowledge route: Worker -> Role validates -> Manager reviews -> Task Master records/audits -> shared knowledge publication. Permanent policy changes require user approval.

## Open build questions to resolve only when needed

- Exact functions and implementation of the three `Retail_Data_SJPL` workers.
- Exact technology/function breakdown and names of the three `REPORTING_DATA` workers; current responsibilities are recorded from interview and need validation against the actual application.
- Exact source directories, database engines, schemas, Databricks job/API details and dashboard technology.
- Final local model/runtime choice and vector database after hardware tests.
- Source priority per data category and conflict resolution rules.
- How Task Master fallback execution is isolated from Manager and how suspension/restore is enforced at Windows process/service level.
- Exact employee/vendor communication permissions beyond current WhatsApp read-only.
