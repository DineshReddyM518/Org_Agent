from pathlib import Path
import json, sys
ROOT = Path(__file__).resolve().parents[1]
checks = []
checks.append(("Python", sys.version.split()[0]))
for rel in [
    "Manager_AI/Manager_Agent/core/manager_agent.py",
    "Task_Master_AI/Task_Master_Agent/core/task_master_agent.py",
    "Task_Master_AI/Task_Master_Agent/governance/audit_ledger.py",
    "Shared_Core/database/repository.py",
    "Shared_Core/validation.py",
    "Shared_Core/governance/governance_policies.json",
    "Shared_Core/database/schema.sql",
    "Key_Role_AI/RC01_Sales_Planning_Target_Setting/README.md",
    "Key_Role_AI/RC01_Sales_Planning_Target_Setting/specification/RC01_SPECIFICATION.md",
    "Key_Role_AI/RC01_Sales_Planning_Target_Setting/core/role_agent.py",
    "Key_Role_AI/RC01_Sales_Planning_Target_Setting/workers/data_intake.py",
    "Key_Role_AI/RC01_Sales_Planning_Target_Setting/workers/target_allocation.py",
    "Key_Role_AI/RC01_Sales_Planning_Target_Setting/workers/monitoring.py",
    "Key_Role_AI/RC01_Sales_Planning_Target_Setting/workers/reporting.py",
]:
    checks.append((rel, "OK" if (ROOT / rel).exists() else "MISSING"))
for name, result in checks:
    print(f"{name}: {result}")
if any(result == "MISSING" for _, result in checks):
    raise SystemExit(1)
print("Foundation file check passed. This does not certify production readiness.")
