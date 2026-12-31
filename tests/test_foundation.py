import json
import sys
import tempfile
import uuid
import threading
import unittest
import shutil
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
from Task_Master_AI.Task_Master_Agent.core.task_master_agent import (
    Severity,
    Task,
    TaskMasterAgent,
)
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
        for bad_id in ("RC", "RCfoo", "RC1", "RC001", "rc01", ""):
            with self.assertRaises(ValueError):
                tm.allocate(task, bad_id)
        allocated = tm.allocate(task, "RC01")
        self.assertEqual(allocated.status, "ASSIGNED")
        self.assertEqual(allocated.owner_agent_id, "RC01")

    def test_manager_rejects_malformed_and_out_of_sequence_role_ids(self):
        manager = ManagerAgent()
        for bad_id in ("RC", "RCfoo", "RC1", "RC001", "rc01", ""):
            with self.assertRaises(ValueError):
                manager.prepare_role_proposal(bad_id, "Example Role", "Example purpose")
        proposal = manager.prepare_role_proposal(
            "RC13", "Example Role", "Example purpose", ("RC01", "RC12")
        )
        self.assertEqual(proposal.role_id, "RC13")
        with self.assertRaises(ValueError):
            manager.prepare_role_proposal(
                "RC12", "Duplicate Role", "Example purpose", ("RC01", "RC12")
            )
        with self.assertRaises(ValueError):
            manager.prepare_role_proposal(
                "RC15", "Skipped Role", "Example purpose", ("RC01", "RC12")
            )

    def test_task_master_requires_approved_role_when_registry_given(self):
        tm = TaskMasterAgent(approved_role_ids=("RC01", "RC02"))
        task = Task("T-2", "Test", "Test task", "USER_DIRECT_INSTRUCTION")
        with self.assertRaises(ValueError):
            tm.allocate(task, "RC03")
        allocated = tm.allocate(task, "RC01")
        self.assertEqual(allocated.owner_agent_id, "RC01")

    def test_task_master_rejects_invalid_priority_and_severity_codes_align(self):
        tm = TaskMasterAgent()
        task = Task("T-3", "Test", "Test task", "USER_DIRECT_INSTRUCTION", priority="P3_MODERATE")
        with self.assertRaises(ValueError):
            tm.allocate(task, "RC01")
        self.assertEqual({level.value for level in Severity}, {"P1", "P2", "P3", "P4"})

    def test_audit_ledger_hash_chain(self):
        tmp = writable_tmpdir()
        try:
            ledger = AuditLedger(Path(tmp) / "audit.jsonl")
            ledger.append("TASK_MASTER", "TEST_EVENT", {"ok": True})
            valid, message = ledger.verify()
            self.assertTrue(valid, message)
            with ledger.path.open("a", encoding="utf-8") as f:
                f.write('{"corrupt":true}\n')
            valid, _ = ledger.verify()
            self.assertFalse(valid)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_audit_ledger_handles_concurrent_appends(self):
        tmp = writable_tmpdir()
        ledger = AuditLedger(Path(tmp) / "audit.jsonl")

        try:
            def worker(index: int) -> None:
                for number in range(5):
                    ledger.append("WORKER", "CONCURRENT_EVENT", {"worker": index, "n": number})

            threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            valid, message = ledger.verify()
            self.assertTrue(valid, message)
            lines = [
                line
                for line in ledger.path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(len(lines), 20)
            hashes = [json.loads(line)["entry_hash"] for line in lines]
            self.assertEqual(len(set(hashes)), 20)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
