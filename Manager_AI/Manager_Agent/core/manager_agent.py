"""Lightweight Manager Agent foundation. No LLM or external tools are connected yet."""
from dataclasses import dataclass
from enum import Enum

from Shared_Core.validation import role_number, validate_role_id


class ProposalStatus(str, Enum):
    DRAFT = "DRAFT"
    AWAITING_USER_INITIAL_APPROVAL = "AWAITING_USER_INITIAL_APPROVAL"
    APPROVED_FOR_DEVELOPMENT = "APPROVED_FOR_DEVELOPMENT"
    DEVELOPMENT = "DEVELOPMENT"
    MANAGER_REVIEW = "MANAGER_REVIEW"
    AWAITING_USER_FINAL_APPROVAL = "AWAITING_USER_FINAL_APPROVAL"
    OPERATIONAL = "OPERATIONAL"
    REJECTED = "REJECTED"


@dataclass
class RoleAgentProposal:
    role_id: str
    role_name: str
    business_purpose: str
    status: ProposalStatus = ProposalStatus.DRAFT


class ManagerAgent:
    """Coordinates organisation development while enforcing human approval gates."""

    def __init__(self, repository=None, audit_ledger=None):
        self._repository = repository
        self._audit_ledger = audit_ledger

    def _sync_proposal(self, proposal: RoleAgentProposal) -> None:
        if self._repository is None:
            return
        existing = self._repository.get_agent(proposal.role_id)
        if existing is None:
            self._repository.register_agent(
                proposal.role_id,
                proposal.role_name,
                "ROLE_TASK_AGENT",
                status=proposal.status.value,
                notes=proposal.business_purpose,
            )
        else:
            self._repository.set_agent_status(
                proposal.role_id, proposal.status.value, notes=proposal.business_purpose
            )

    def _audit(self, event_type: str, proposal: RoleAgentProposal, **extra) -> None:
        if self._audit_ledger is None:
            return
        details = {
            "role_id": proposal.role_id,
            "role_name": proposal.role_name,
            "status": proposal.status.value,
        }
        details.update(extra)
        self._audit_ledger.append("MANAGER", event_type, details)

    def _record_user_decision(
        self, proposal: RoleAgentProposal, gate: str, approved: bool
    ) -> None:
        if self._repository is None:
            return
        approval = self._repository.create_approval(
            "ROLE_AGENT", proposal.role_id, gate
        )
        self._repository.decide_approval(
            approval["approval_id"],
            "APPROVED" if approved else "REJECTED",
            "USER",
            reason=f"{gate} for {proposal.role_id}",
        )

    def prepare_role_proposal(
        self,
        role_id: str,
        role_name: str,
        business_purpose: str,
        existing_role_ids: tuple[str, ...] = (),
    ) -> RoleAgentProposal:
        validate_role_id(role_id)
        if existing_role_ids:
            if role_id in existing_role_ids:
                raise ValueError(f"Role ID {role_id} already exists.")
            next_number = max(role_number(existing) for existing in existing_role_ids) + 1
            if role_number(role_id) != next_number:
                raise ValueError(
                    f"Role IDs must be sequential; expected RC{next_number:02d}."
                )
        if not role_name.strip() or not business_purpose.strip():
            raise ValueError("Role name and business purpose are required.")
        proposal = RoleAgentProposal(
            role_id=role_id,
            role_name=role_name.strip(),
            business_purpose=business_purpose.strip(),
            status=ProposalStatus.AWAITING_USER_INITIAL_APPROVAL,
        )
        self._sync_proposal(proposal)
        self._audit("ROLE_PROPOSAL_PREPARED", proposal)
        return proposal

    def record_initial_user_approval(self, proposal: RoleAgentProposal, approved: bool) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.AWAITING_USER_INITIAL_APPROVAL:
            raise ValueError("Proposal is not waiting for initial user approval.")
        proposal.status = (
            ProposalStatus.APPROVED_FOR_DEVELOPMENT if approved else ProposalStatus.REJECTED
        )
        self._sync_proposal(proposal)
        self._record_user_decision(proposal, "initial_user_approval", approved)
        self._audit(
            "ROLE_INITIAL_APPROVAL_RECORDED", proposal, approved=approved, decided_by="USER"
        )
        return proposal

    def start_development(self, proposal: RoleAgentProposal) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.APPROVED_FOR_DEVELOPMENT:
            raise ValueError("Initial user approval is required before development starts.")
        proposal.status = ProposalStatus.DEVELOPMENT
        self._sync_proposal(proposal)
        self._audit("ROLE_DEVELOPMENT_STARTED", proposal)
        return proposal

    def submit_for_manager_review(self, proposal: RoleAgentProposal) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.DEVELOPMENT:
            raise ValueError("Only a proposal in DEVELOPMENT can be submitted for review.")
        proposal.status = ProposalStatus.MANAGER_REVIEW
        self._sync_proposal(proposal)
        self._audit("ROLE_SUBMITTED_FOR_MANAGER_REVIEW", proposal)
        return proposal

    def pass_manager_review(self, proposal: RoleAgentProposal, passed: bool) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.MANAGER_REVIEW:
            raise ValueError("Proposal is not in MANAGER_REVIEW.")
        proposal.status = (
            ProposalStatus.AWAITING_USER_FINAL_APPROVAL if passed else ProposalStatus.DEVELOPMENT
        )
        self._sync_proposal(proposal)
        self._audit("ROLE_MANAGER_REVIEW_RECORDED", proposal, passed=passed)
        return proposal

    def record_final_user_approval(self, proposal: RoleAgentProposal, approved: bool) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.AWAITING_USER_FINAL_APPROVAL:
            raise ValueError("Proposal is not waiting for final user approval.")
        proposal.status = ProposalStatus.OPERATIONAL if approved else ProposalStatus.DEVELOPMENT
        self._sync_proposal(proposal)
        self._record_user_decision(proposal, "final_user_approval", approved)
        self._audit(
            "ROLE_FINAL_APPROVAL_RECORDED", proposal, approved=approved, decided_by="USER"
        )
        return proposal
