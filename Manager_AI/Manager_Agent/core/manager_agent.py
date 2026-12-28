"""Lightweight Manager Agent foundation. No LLM or external tools are connected yet."""
from dataclasses import dataclass
from enum import Enum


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

    def prepare_role_proposal(self, role_id: str, role_name: str, business_purpose: str) -> RoleAgentProposal:
        if not role_id.startswith("RC"):
            raise ValueError("Role IDs must use the organisation-wide RC numbering format.")
        if not role_name.strip() or not business_purpose.strip():
            raise ValueError("Role name and business purpose are required.")
        return RoleAgentProposal(
            role_id=role_id,
            role_name=role_name.strip(),
            business_purpose=business_purpose.strip(),
            status=ProposalStatus.AWAITING_USER_INITIAL_APPROVAL,
        )

    def record_initial_user_approval(self, proposal: RoleAgentProposal, approved: bool) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.AWAITING_USER_INITIAL_APPROVAL:
            raise ValueError("Proposal is not waiting for initial user approval.")
        proposal.status = (
            ProposalStatus.APPROVED_FOR_DEVELOPMENT if approved else ProposalStatus.REJECTED
        )
        return proposal

    def start_development(self, proposal: RoleAgentProposal) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.APPROVED_FOR_DEVELOPMENT:
            raise ValueError("Initial user approval is required before development starts.")
        proposal.status = ProposalStatus.DEVELOPMENT
        return proposal

    def submit_for_manager_review(self, proposal: RoleAgentProposal) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.DEVELOPMENT:
            raise ValueError("Only a proposal in DEVELOPMENT can be submitted for review.")
        proposal.status = ProposalStatus.MANAGER_REVIEW
        return proposal

    def pass_manager_review(self, proposal: RoleAgentProposal, passed: bool) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.MANAGER_REVIEW:
            raise ValueError("Proposal is not in MANAGER_REVIEW.")
        proposal.status = (
            ProposalStatus.AWAITING_USER_FINAL_APPROVAL if passed else ProposalStatus.DEVELOPMENT
        )
        return proposal

    def record_final_user_approval(self, proposal: RoleAgentProposal, approved: bool) -> RoleAgentProposal:
        if proposal.status != ProposalStatus.AWAITING_USER_FINAL_APPROVAL:
            raise ValueError("Proposal is not waiting for final user approval.")
        proposal.status = ProposalStatus.OPERATIONAL if approved else ProposalStatus.DEVELOPMENT
        return proposal
