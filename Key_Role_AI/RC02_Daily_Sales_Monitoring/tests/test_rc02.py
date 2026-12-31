import json
import sys
import unittest
import uuid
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

from Key_Role_AI.RC02_Daily_Sales_Monitoring.core.role_agent import DailySalesMonitoringRoleAgent
from Key_Role_AI.RC02_Daily_Sales_Monitoring.workers.data_intake import (
    DailySalesIntakeWorker,
    DailySalesDataValidationError,
)
from Key_Role_AI.RC02_Daily_Sales_Monitoring.workers.monitoring import (
    DailySalesMonitoringError,
    DailySalesMonitoringWorker,
)
from Key_Role_AI.RC02_Daily_Sales_Monitoring.workers.reporting import (
    DailyReportingError,
    DailyReportingWorker,
)
from Key_Role_AI.RC02_Daily_Sales_Monitoring.workers.underperforming import (
    UnderperformingStoreWorker,
)


CSV_CONTENT = """Billing Date,STORE_NAME,Quantity,MRP VALUE,Category,Brand Name,REGION_NAME
2026-01-05,Store Alpha,1,899.0,CH,PW,Region A
2026-01-05,Store Beta,1,349.0,CH,PW,Region B
2026-01-05,Store Gamma,2,698.0,CH,PW,Region B
2026-01-05,Store Delta,1,299.0,BR,PW,Region C
2026-01-05,Store Epsilon,1,599.0,BR,PW,Region D
2026-01-06,Store Alpha,1,599.0,ER,PW,Region A
2026-01-06,Store Beta,3,1047.0,CH,PW,Region B
"""


class RC02WorkerTests(unittest.TestCase):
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
        records = DailySalesIntakeWorker().load_csv(self._write_csv(CSV_CONTENT))
        self.assertEqual(len(records), 7)
        self.assertEqual(records[0]["store_name"], "Store Alpha")
        self.assertEqual(records[0]["billing_date"], "2026-01-05")
        self.assertEqual(records[0]["quantity"], 1)
        self.assertEqual(records[0]["mrp_value"], 899.0)

    def test_intake_rejects_invalid_date(self):
        csv_text = """Billing Date,STORE_NAME,Quantity,MRP VALUE
not-a-date,Store One,1,100
"""
        with self.assertRaises(DailySalesDataValidationError):
            DailySalesIntakeWorker().load_csv(self._write_csv(csv_text))

    def test_intake_rejects_missing_column(self):
        with self.assertRaises(DailySalesDataValidationError) as context:
            DailySalesIntakeWorker().load_csv(self._write_csv("Billing Date,STORE_NAME\n2026-01-05,One\n"))
        self.assertIn("MRP VALUE", str(context.exception))

    def test_intake_rejects_negative_values(self):
        csv_text = """Billing Date,STORE_NAME,Quantity,MRP VALUE
2026-01-05,Store One,-1,100
"""
        with self.assertRaises(DailySalesDataValidationError) as context:
            DailySalesIntakeWorker().load_csv(self._write_csv(csv_text))
        self.assertIn("cannot be negative", str(context.exception))

    # ---------------------------------------------------------------- W02
    def test_monitoring_threshold_boundaries(self):
        worker = DailySalesMonitoringWorker()
        self.assertEqual(worker.classify(100.0), "ON_TRACK")
        self.assertEqual(worker.classify(100.01), "ON_TRACK")
        self.assertEqual(worker.classify(99.99), "MONITOR")
        self.assertEqual(worker.classify(90.0), "MONITOR")
        self.assertEqual(worker.classify(89.99), "WARNING")
        self.assertEqual(worker.classify(75.0), "WARNING")
        self.assertEqual(worker.classify(74.99), "CRITICAL")
        self.assertEqual(worker.classify(None), "NO_TARGET")

    def test_monitoring_summarises(self):
        worker = DailySalesMonitoringWorker()
        monitored = worker.monitor([]) if hasattr(worker, 'monitor') else []
        # summarise directly
        rows = [
            {"entity_id": "S01", "target": 100, "actual": 105, "achievement_pct": 105.0, "variance": 5, "status": "ON_TRACK"},
            {"entity_id": "S02", "target": 100, "actual": 80, "achievement_pct": 80.0, "variance": -20, "status": "WARNING"},
            {"entity_id": "S03", "target": 100, "actual": 50, "achievement_pct": 50.0, "variance": -50, "status": "CRITICAL"},
        ]
        summary = worker.summarise(rows)
        self.assertEqual(summary["entity_count"], 3)
        self.assertEqual(summary["status_counts"]["ON_TRACK"], 1)
        self.assertEqual(summary["status_counts"]["WARNING"], 1)
        self.assertEqual(summary["status_counts"]["CRITICAL"], 1)
        self.assertEqual(summary["underperforming_entities"], ["S02", "S03"])
        self.assertEqual(summary["critical_entities"], ["S03"])

    def test_monitoring_rejects_invalid_thresholds(self):
        with self.assertRaises(DailySalesMonitoringError):
            DailySalesMonitoringWorker({"on_track_min": 90, "monitor_min": 100, "warning_min": 75})

    # ---------------------------------------------------------------- W03
    def test_underperforming_identification(self):
        worker = UnderperformingStoreWorker()
        rows = [
            {"entity_id": "S01", "status": "ON_TRACK", "achievement_pct": 105.0},
            {"entity_id": "S02", "status": "WARNING", "achievement_pct": 85.0, "actual": 85, "target": 100},
            {"entity_id": "S03", "status": "CRITICAL", "achievement_pct": 50.0, "actual": 50, "target": 100},
        ]
        result = worker.identify(rows)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["entity_id"], "S02")
        self.assertEqual(result[0]["severity"], "WARNING")
        self.assertEqual(result[1]["entity_id"], "S03")
        self.assertEqual(result[1]["severity"], "CRITICAL")

    # ---------------------------------------------------------------- W04
    def test_report_requires_traceability_fields_and_valid_reliability(self):
        worker = DailyReportingWorker()
        kwargs = dict(
            title="Daily Sales Draft",
            reporting_period="2026-01-05",
            entity_scope="All stores",
            source_references=["sales.csv"],
            calculation="Daily sales aggregated per store",
            output_type="DRAFT_DAILY_SALES_MONITORING_REPORT",
            limitations="Test only",
            validation_status="DRAFT_PENDING_REVIEW",
            reliability_level="MEDIUM_CONFIDENCE",
            content={"ok": True},
        )
        report = worker.build_report(**kwargs)
        self.assertEqual(report["report_status"], "DRAFT_PENDING_REVIEW")
        self.assertEqual(report["source_references"], ["sales.csv"])
        with self.assertRaises(DailyReportingError):
            worker.build_report(**{**kwargs, "source_references": []})
        with self.assertRaises(DailyReportingError):
            worker.build_report(**{**kwargs, "reliability_level": "CONFIDENT"})

    # ---------------------------------------------------------------- Role flow
    def test_role_agent_end_to_end_draft_flow(self):
        agent = DailySalesMonitoringRoleAgent()
        self.assertEqual(agent.ROLE_ID, "RC02")
        self.assertEqual(agent.ROLE_NAME, "Daily Sales Monitoring")
        agent.load_source(self._write_csv(CSV_CONTENT))
        self.assertEqual(len(agent.records), 7)
        targets = {
            "Store Alpha": 1000.0,
            "Store Beta": 500.0,
            "Store Gamma": 700.0,
            "Store Delta": 300.0,
            "Store Epsilon": 600.0,
        }
        result = agent.evaluate_daily(targets, "2026-01-05")
        self.assertEqual(result["reporting_date"], "2026-01-05")
        self.assertEqual(result["summary"]["entity_count"], 5)
        # Store Alpha: 899/1000 = 89.9% -> WARNING
        alpha = next(r for r in result["monitored"] if r["entity_id"] == "Store Alpha")
        self.assertEqual(alpha["status"], "WARNING")
        # Store Beta: 349/500 = 69.8% -> CRITICAL
        beta = next(r for r in result["monitored"] if r["entity_id"] == "Store Beta")
        self.assertEqual(beta["status"], "CRITICAL")
        report = agent.build_draft_report(
            "2026-01-05", "All stores", "Dummy data; draft only."
        )
        self.assertEqual(report["report_status"], "DRAFT_PENDING_REVIEW")
        self.assertEqual(report["validation_status"], "DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW")
        saved = agent.reporting.save_report(
            report, self.tmp / "outputs", "rc02_draft.json"
        )
        loaded = json.loads(saved.read_text(encoding="utf-8"))
        self.assertEqual(loaded["content"]["summary"]["entity_count"], 5)


if __name__ == "__main__":
    unittest.main()
