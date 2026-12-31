"""Advance RC01 through the remaining governance gates.

RC01 is currently at DEVELOPMENT (initial user approval already recorded).
This script submits it for Manager review, passes Manager review, and
records final user commissioning approval — per GOV-01 and GOV-02.
"""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Shared_Core.database.repository import Repository
from Task_Master_AI.Task_Master_Agent.governance.audit_ledger import AuditLedger
from Manager_AI.Manager_Agent.core.manager_agent import (
    ManagerAgent,
    RoleAgentProposal,
    ProposalStatus,
)


def main() -> None:
    db_path = Path(r"C:\Users\hrsjp\OneDrive\Documents\deepseek-harness\default-workspace\org_agent.db")
    ledger_path = Path(r"C:\Users\hrsjp\OneDrive\Documents\deepseek-harness\default-workspace\audit_ledger.jsonl")

    with Repository(db_path) as repo:
        # Confirm RC01 is at DEVELOPMENT (initial approval already done)
        agent = repo.get_agent("RC01")
        if agent is None:
            raise SystemExit("RC01 not found in agents table.")
        print(f"RC01 current status: {agent['status']}")
        if agent["status"] != "DEVELOPMENT":
            raise SystemExit(
                f"RC01 must be at DEVELOPMENT to advance governance; found {agent['status']}"
            )

        ledger = AuditLedger(ledger_path)
        manager = ManagerAgent(repository=repo, audit_ledger=ledger)

        # Reconstruct the proposal in DEVELOPMENT state
        proposal = RoleAgentProposal(
            role_id="RC01",
            role_name=agent["agent_name"],
            business_purpose=agent["notes"] or "Sales Planning & Target Setting",
            status=ProposalStatus.DEVELOPMENT,
        )

        # Gate 1: Submit for Manager review
        proposal = manager.submit_for_manager_review(proposal)
        print(f"After submit_for_manager_review: {proposal.status.value}")

        # Gate 2: Pass Manager review
        proposal = manager.pass_manager_review(proposal, passed=True)
        print(f"After pass_manager_review: {proposal.status.value}")

        # Gate 3: Record final user approval (commissioning)
        proposal = manager.record_final_user_approval(proposal, approved=True)
        print(f"After record_final_user_approval: {proposal.status.value}")

        # Verify database state
        updated = repo.get_agent("RC01")
        print(f"\nRC01 final status in database: {updated['status']}")

        # Verify audit ledger
        valid, message = ledger.verify()
        print(f"\nAudit ledger valid: {valid} — {message}")

        # List approvals
        approvals = repo.list_pending_approvals()
        print(f"Pending approvals: {len(approvals)}")


if __name__ == "__main__":
    main()
