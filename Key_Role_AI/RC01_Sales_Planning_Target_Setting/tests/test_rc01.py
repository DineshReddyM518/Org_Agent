import json
import sys
import tempfile
import uuid
import unittest
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

# Writable test workspace (sandbox blocks AppData\Local\Temp)
TEST_WORKSPACE = Path(r"C:\Users\hrsjp\OneDrive\Documents\deepseek-harness\default-workspace\org_agent_tests")
TEST_WORKSPACE.mkdir(parents=True, exist_ok=True)


def writable_tmpdir() -> Path:
    """Create a unique writable temp directory under the test workspace."""
    d = TEST_WORKSPACE / f"test_{uuid.uuid4().hex[:8]}"
    d.mkdir(parents=True, exist_ok=True)
    return d

from Key_Role_AI.RC01_Sales_Planning_Target_Setting.core.role_agent import SalesPlanningRoleAgent
from Key_Role_AI.RC01_Sales_Planning_Target_Setting.workers.data_intake import (
    DataIntakeWorker,
    DataValidationError,
)
from Key_Role_AI.RC01_Sales_Planning_Target_Setting.workers.monitoring import (
    MonitoringError,
    MonitoringWorker,
)
from Key_Role_AI.RC01_Sales_Planning_Target_Setting.workers.reporting import (
    ReportingError,
    ReportingWorker,
)
from Key_Role_AI.RC01_Sales_Planning_Target_Setting.workers.target_allocation import (
    TargetAllocationError,
    TargetAllocationWorker,
)

CSV_CONTENT = """entity_id,entity_name,prior_year_sales,recent_3m_avg
S01,Store One,500000,45000
S02,Store Two,300000,28000
S03,Store Three,200000,19000
"""


class RC01WorkerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = writable_tmpdir()
        self.tmp = self._tmp

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _write_csv(self, content: str, name: str = "sales.csv") -> Path:
        path = self.tmp / name
        path.write_text(content, encoding="utf-8")
        return path

    # ---------------------------------------------------------------- W01
    def test_intake_loads_valid_csv(self):
        records = DataIntakeWorker().load_csv(self._write_csv(CSV_CONTENT))
        self.assertEqual(len(records), 3)
        self.assertEqual(records[0]["entity_id"], "S01")
        self.assertEqual(records[0]["prior_year_sales"], 500000.0)
        self.assertEqual(records[0]["stock_capacity"], 0.0)

    def test_intake_rejects_invalid_data(self):
        csv_text = """entity_id,prior_year_sales
S01,100
S01,200
S02,-5
S03,abc
"""
        with self.assertRaises(DataValidationError) as context:
            DataIntakeWorker().load_csv(self._write_csv(csv_text))
        message = str(context.exception)
        self.assertIn("duplicate entity_id", message)
        self.assertIn("cannot be negative", message)
        self.assertIn("must be numeric", message)

    def test_intake_rejects_missing_column(self):
        with self.assertRaises(DataValidationError) as context:
            DataIntakeWorker().load_csv(self._write_csv("entity_id,name\nS01,One\n"))
        self.assertIn("prior_year_sales", str(context.exception))

    # ---------------------------------------------------------------- W02
    def test_allocation_is_proportional_and_sums_exactly(self):
        worker = TargetAllocationWorker()
        records = [
            {"entity_id": "S01", "prior_year_sales": 500},
            {"entity_id": "S02", "prior_year_sales": 300},
            {"entity_id": "S03", "prior_year_sales": 200},
        ]
        plan = worker.allocate(1000.0, records, {"prior_year_sales": 1.0})
        targets = {row["entity_id"]: float(row["allocated_target"]) for row in plan}
        self.assertEqual(targets, {"S01": 500.0, "S02": 300.0, "S03": 200.0})
        self.assertAlmostEqual(sum(targets.values()), 1000.0)

    def test_allocation_reconciles_rounding_remainder(self):
        worker = TargetAllocationWorker()
        records = [
            {"entity_id": "A", "prior_year_sales": 1},
            {"entity_id": "B", "prior_year_sales": 1},
            {"entity_id": "C", "prior_year_sales": 1},
        ]
        plan = worker.allocate(100.0, records, {"prior_year_sales": 1.0})
        total = sum(float(row["allocated_target"]) for row in plan)
        self.assertEqual(round(total, 2), 100.0)

    def test_allocation_validates_weights_and_factors(self):
        worker = TargetAllocationWorker()
        records = [{"entity_id": "S01", "prior_year_sales": 100}]
        with self.assertRaises(TargetAllocationError):
            worker.allocate(100.0, records, {})
        with self.assertRaises(TargetAllocationError):
            worker.allocate(100.0, records, {"unknown_factor": 1.0})
        with self.assertRaises(TargetAllocationError):
            worker.allocate(100.0, records, {"prior_year_sales": -1.0})
        with self.assertRaises(TargetAllocationError):
            worker.allocate(100.0, records, {"prior_year_sales": 0.0})
        with self.assertRaises(TargetAllocationError):
            worker.allocate(0.0, records, {"prior_year_sales": 1.0})

    # ---------------------------------------------------------------- W03
    def test_monitoring_threshold_boundaries(self):
        worker = MonitoringWorker()
        self.assertEqual(worker.classify(100.0), "ON_TRACK")
        self.assertEqual(worker.classify(100.01), "ON_TRACK")
        self.assertEqual(worker.classify(99.99), "MONITOR")
        self.assertEqual(worker.classify(90.0), "MONITOR")
        self.assertEqual(worker.classify(89.99), "WARNING")
        self.assertEqual(worker.classify(75.0), "WARNING")
        self.assertEqual(worker.classify(74.99), "CRITICAL")
        self.assertEqual(worker.classify(None), "NO_TARGET")

    def test_monitoring_summarises_underperforming_entities(self):
        worker = MonitoringWorker()
        monitored = worker.monitor(
            [
                {"entity_id": "S01", "target": 100, "actual": 105},
                {"entity_id": "S02", "target": 100, "actual": 80},
                {"entity_id": "S03", "target": 100, "actual": 50},
            ]
        )
        self.assertEqual([row["status"] for row in monitored], ["ON_TRACK", "WARNING", "CRITICAL"])
        summary = worker.summarise(monitored)
        self.assertEqual(summary["underperforming_entities"], ["S02", "S03"])
        self.assertEqual(summary["critical_entities"], ["S03"])
        self.assertEqual(summary["overall_achievement_pct"], 78.33)

    def test_monitoring_rejects_invalid_thresholds(self):
        with self.assertRaises(MonitoringError):
            MonitoringWorker({"on_track_min": 90, "monitor_min": 100, "warning_min": 75})

    # ---------------------------------------------------------------- W04
    def test_report_requires_traceability_fields_and_valid_reliability(self):
        worker = ReportingWorker()
        kwargs = dict(
            title="Draft",
            reporting_period="2026-12",
            entity_scope="All stores",
            source_references=["sales.csv"],
            calculation="Test calculation",
            output_type="DRAFT_REPORT",
            limitations="Test only",
            validation_status="DRAFT_PENDING_REVIEW",
            reliability_level="MEDIUM_CONFIDENCE",
            content={"ok": True},
        )
        report = worker.build_report(**kwargs)
        self.assertEqual(report["report_status"], "DRAFT_PENDING_REVIEW")
        self.assertEqual(report["source_references"], ["sales.csv"])
        with self.assertRaises(ReportingError):
            worker.build_report(**{**kwargs, "source_references": []})
        with self.assertRaises(ReportingError):
            worker.build_report(**{**kwargs, "reliability_level": "CONFIDENT"})

    # ---------------------------------------------------------------- Role flow
    def test_role_agent_end_to_end_draft_flow(self):
        agent = SalesPlanningRoleAgent()
        self.assertEqual(agent.ROLE_ID, "RC01")
        agent.load_source(self._write_csv(CSV_CONTENT))
        weights = {"prior_year_sales": 0.6, "recent_3m_avg": 0.4}
        plan = agent.build_target_plan(1000000.0, weights)
        self.assertEqual(len(plan), 3)
        self.assertAlmostEqual(
            sum(float(row["allocated_target"]) for row in plan), 1000000.0
        )
        result = agent.evaluate({"S01": 600000.0, "S02": 270000.0, "S03": 100000.0})
        self.assertEqual(result["summary"]["entity_count"], 3)
        report = agent.build_draft_report(
            "2026-12", "Hyderabad stores", "Dummy data; draft only."
        )
        self.assertEqual(report["report_status"], "DRAFT_PENDING_REVIEW")
        self.assertEqual(report["validation_status"], "DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW")
        saved = agent.reporting.save_report(
            report, self.tmp / "outputs", "rc01_draft.json"
        )
        loaded = json.loads(saved.read_text(encoding="utf-8"))
        self.assertEqual(loaded["content"]["summary"]["entity_count"], 3)


if __name__ == "__main__":
    unittest.main()
