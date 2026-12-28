import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Manager_AI.Manager_Agent.core.manager_agent import ManagerAgent, ProposalStatus
from Task_Master_AI.Task_Master_Agent.core.task_master_agent import TaskMasterAgent, Task
from Task_Master_AI.Task_Master_Agent.governance.audit_ledger import AuditLedger


class FoundationTests(unittest.TestCase):
    def test_manager_requires_initial_user_approval(self):
        manager = ManagerAgent()
        proposal = manager.prepare_role_proposal("RC13", "Example Role", "Example purpose")
        self.assertEqual(proposal.status, ProposalStatus.AWAITING_USER_INITIAL_APPROVAL)
        manager.record_initial_user_approval(proposal, False)
        self.assertEqual(proposal.status, ProposalStatus.REJECTED)

    def test_manager_can_start_development_only_after_initial_approval(self):
        manager = ManagerAgent()
        proposal = manager.prepare_role_proposal("RC13", "Example Role", "Example purpose")
        with self.assertRaises(ValueError):
            manager.start_development(proposal)
        manager.record_initial_user_approval(proposal, True)
        manager.start_development(proposal)
        self.assertEqual(proposal.status, ProposalStatus.DEVELOPMENT)

    def test_manager_requires_development_before_review(self):
        manager = ManagerAgent()
        proposal = manager.prepare_role_proposal("RC13", "Example Role", "Example purpose")
        with self.assertRaises(ValueError):
            manager.submit_for_manager_review(proposal)

    def test_task_master_allocates_only_to_rc_role_ids(self):
        tm = TaskMasterAgent()
        task = Task("T-1", "Test", "Test task", "USER_DIRECT_INSTRUCTION")
        with self.assertRaises(ValueError):
            tm.allocate(task, "MGR-01")
        allocated = tm.allocate(task, "RC01")
        self.assertEqual(allocated.status, "ASSIGNED")
        self.assertEqual(allocated.owner_agent_id, "RC01")

    def test_audit_ledger_hash_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = AuditLedger(Path(tmp) / "audit.jsonl")
            ledger.append("TASK_MASTER", "TEST_EVENT", {"ok": True})
            valid, message = ledger.verify()
            self.assertTrue(valid, message)
            with ledger.path.open("a", encoding="utf-8") as f:
                f.write('{"corrupt":true}\n')
            valid, _ = ledger.verify()
            self.assertFalse(valid)


if __name__ == "__main__":
    unittest.main()
