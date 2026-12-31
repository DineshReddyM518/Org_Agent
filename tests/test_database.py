import json
import sys
import tempfile
import uuid
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Writable test workspace (sandbox blocks AppData\Local\Temp)
TEST_WORKSPACE = Path(r"C:\Users\hrsjp\OneDrive\Documents\deepseek-harness\default-workspace\org_agent_tests")
TEST_WORKSPACE.mkdir(parents=True, exist_ok=True)


def writable_tmpdir() -> Path:
    """Create a unique writable temp directory under the test workspace."""
    d = TEST_WORKSPACE / f"test_{uuid.uuid4().hex[:8]}"
    d.mkdir(parents=True, exist_ok=True)
    return d

from Manager_AI.Manager_Agent.core.manager_agent import ManagerAgent, ProposalStatus
from Shared_Core.database.repository import Repository
from Task_Master_AI.Task_Master_Agent.core.task_master_agent import Task, TaskMasterAgent
from Task_Master_AI.Task_Master_Agent.governance.audit_ledger import AuditLedger


class DatabaseRepositoryTests(unittest.TestCase):
    def setUp(self):
        self._tmp = writable_tmpdir()
        self.repo = Repository(self._tmp / "test_org_agent.db")

    def tearDown(self):
        self.repo.close()
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_seed_role_registry_is_idempotent_and_matches_registry(self):
        inserted = self.repo.seed_role_registry()
        self.assertEqual(len(inserted), 12)
        self.assertEqual(inserted[0], "RC01")
        self.assertEqual(inserted[-1], "RC12")
        self.assertEqual(self.repo.seed_role_registry(), [])
        agents = self.repo.list_agents()
        self.assertEqual(len(agents), 12)
        self.assertEqual(agents[0]["status"], "PLANNED")
        self.assertEqual(agents[0]["agent_type"], "ROLE_TASK_AGENT")

    def test_task_lifecycle_persists_events_and_validates_transitions(self):
        self.repo.seed_role_registry()
        with self.assertRaises(ValueError):
            self.repo.create_task(
                "T-BAD", "Bad", "Bad owner", "USER_DIRECT_INSTRUCTION", owner_agent_id="RC99"
            )
        with self.assertRaises(ValueError):
            self.repo.create_task(
                "T-BAD2", "Bad", "Bad priority", "USER_DIRECT_INSTRUCTION", priority="P9"
            )
        task = self.repo.create_task(
            "T-1", "Daily sales summary", "Summarise sales", "USER_DIRECT_INSTRUCTION"
        )
        self.assertEqual(task["status"], "NEW")
        assigned = self.repo.assign_task("T-1", "RC01")
        self.assertEqual(assigned["owner_agent_id"], "RC01")
        self.assertEqual(assigned["status"], "ASSIGNED")
        with self.assertRaises(ValueError):
            self.repo.update_task_status("T-1", "COMPLETED", "MANAGER")
        moved = self.repo.update_task_status("T-1", "IN_PROGRESS", "RC01")
        self.assertEqual(moved["status"], "IN_PROGRESS")
        self.repo.update_task_status("T-1", "SUBMITTED", "RC01")
        events = self.repo.get_task_events("T-1")
        self.assertEqual(
            [event["event_type"] for event in events],
            ["TASK_CREATED", "TASK_ASSIGNED", "STATUS_CHANGED", "STATUS_CHANGED"],
        )
        self.assertEqual(events[-1]["old_status"], "IN_PROGRESS")
        self.assertEqual(events[-1]["new_status"], "SUBMITTED")

    def test_task_master_allocation_persists_when_repository_given(self):
        self.repo.seed_role_registry()
        tm = TaskMasterAgent(repository=self.repo)
        task = tm.allocate(Task("T-2", "Test", "Test task", "USER_DIRECT_INSTRUCTION"), "RC01")
        self.assertEqual(task.status, "ASSIGNED")
        stored = self.repo.get_task("T-2")
        self.assertIsNotNone(stored)
        self.assertEqual(stored["owner_agent_id"], "RC01")
        self.assertEqual(stored["status"], "ASSIGNED")
        self.assertEqual(len(self.repo.get_task_events("T-2")), 2)
        with self.assertRaises(ValueError):
            tm.allocate(Task("T-3", "Test", "Test task", "USER_DIRECT_INSTRUCTION"), "RC99")

    def test_manager_proposal_status_is_persisted_when_repository_given(self):
        self.repo.seed_role_registry()
        ledger = AuditLedger(self._tmp / "audit.jsonl")
        manager = ManagerAgent(repository=self.repo, audit_ledger=ledger)
        proposal = manager.prepare_role_proposal(
            "RC13", "Example Role", "Example purpose", ("RC01", "RC12")
        )
        self.assertEqual(
            self.repo.get_agent("RC13")["status"],
            ProposalStatus.AWAITING_USER_INITIAL_APPROVAL.value,
        )
        manager.record_initial_user_approval(proposal, True)
        manager.start_development(proposal)
        manager.submit_for_manager_review(proposal)
        manager.pass_manager_review(proposal, True)
        manager.record_final_user_approval(proposal, True)
        self.assertEqual(self.repo.get_agent("RC13")["status"], "OPERATIONAL")
        valid, message = ledger.verify()
        self.assertTrue(valid, message)
        events = [
            json.loads(line)["event_type"]
            for line in ledger.path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(
            events,
            [
                "ROLE_PROPOSAL_PREPARED",
                "ROLE_INITIAL_APPROVAL_RECORDED",
                "ROLE_DEVELOPMENT_STARTED",
                "ROLE_SUBMITTED_FOR_MANAGER_REVIEW",
                "ROLE_MANAGER_REVIEW_RECORDED",
                "ROLE_FINAL_APPROVAL_RECORDED",
            ],
        )
        approvals = self.repo.connection.execute(
            "SELECT gate, decision, decided_by FROM approvals ORDER BY approval_id"
        ).fetchall()
        self.assertEqual(
            [(row["gate"], row["decision"], row["decided_by"]) for row in approvals],
            [
                ("initial_user_approval", "APPROVED", "USER"),
                ("final_user_approval", "APPROVED", "USER"),
            ],
        )

    def test_task_model_fields_persist_and_allocation_is_audited(self):
        self.repo.seed_role_registry()
        ledger = AuditLedger(self._tmp / "task_audit.jsonl")
        tm = TaskMasterAgent(repository=self.repo, audit_ledger=ledger)
        task = Task(
            "T-5",
            "Reconcile sales",
            "Reconcile WhatsApp sales",
            "USER_DIRECT_INSTRUCTION",
            priority="P1",
            created_by="USER",
            due_at="2026-12-31T18:00:00+05:30",
            evidence_reference="whatsapp/batch-01.txt",
            reliability_level="MEDIUM_CONFIDENCE",
        )
        tm.allocate(task, "RC01")
        stored = self.repo.get_task("T-5")
        self.assertEqual(stored["created_by"], "USER")
        self.assertEqual(stored["due_at"], "2026-12-31T18:00:00+05:30")
        self.assertEqual(stored["evidence_reference"], "whatsapp/batch-01.txt")
        self.assertEqual(stored["reliability_level"], "MEDIUM_CONFIDENCE")
        self.assertEqual(stored["priority"], "P1")
        self.assertEqual(stored["owner_agent_id"], "RC01")
        self.assertTrue(task.created_at and task.updated_at)
        valid, message = ledger.verify()
        self.assertTrue(valid, message)
        event = json.loads(ledger.path.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(event["event_type"], "TASK_ALLOCATED")
        self.assertEqual(event["details"]["task_id"], "T-5")
        self.assertEqual(event["details"]["owner_agent_id"], "RC01")

    def test_approvals_outputs_and_knowledge_records(self):
        self.repo.seed_role_registry()
        self.repo.create_task("T-4", "Test", "Test task", "USER_DIRECT_INSTRUCTION")
        approval = self.repo.create_approval("ROLE_AGENT", "RC13", "initial_approval")
        self.assertEqual(approval["decision"], "PENDING")
        decided = self.repo.decide_approval(approval["approval_id"], "APPROVED", "USER")
        self.assertEqual(decided["decision"], "APPROVED")
        with self.assertRaises(ValueError):
            self.repo.decide_approval(approval["approval_id"], "REJECTED", "USER")
        output = self.repo.add_output(
            "OUT-1", "T-4", "RC01", "REPORT", "outputs/out-1.pdf",
            ["source.csv"], "First draft", "VERIFIED",
        )
        self.assertEqual(output["reliability_level"], "VERIFIED")
        with self.assertRaises(ValueError):
            self.repo.add_output(
                "OUT-2", "T-4", "RC01", "REPORT", "outputs/out-2.pdf",
                [], "Bad level", "CONFIDENT",
            )
        knowledge = self.repo.add_knowledge_record(
            "KN-1", "SOP", "SOP", "docs/sop.md", "source.csv", "RC01"
        )
        self.assertEqual(knowledge["status"], "PROPOSED")


if __name__ == "__main__":
    unittest.main()
