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

from Key_Role_AI.RC03_Store_Performance.core.role_agent import StorePerformanceRoleAgent
from Key_Role_AI.RC03_Store_Performance.workers.data_intake import (
    StoreDataIntakeWorker,
    StoreDataValidationError,
)
from Key_Role_AI.RC03_Store_Performance.workers.metrics import (
    StorePerformanceMetricsError,
    StorePerformanceMetricsWorker,
)
from Key_Role_AI.RC03_Store_Performance.workers.ranking import (
    StoreRankingError,
    StoreRankingWorker,
)
from Key_Role_AI.RC03_Store_Performance.workers.reporting import (
    StoreReportingError,
    StoreReportingWorker,
)


SALES_CSV = """Billing Date,STORE_NAME,Quantity,MRP VALUE,Category,Brand Name,REGION_NAME
2026-01-05,Store Alpha,1,899.0,CH,PW,Region A
2026-01-05,Store Beta,1,349.0,CH,PW,Region B
2026-01-05,Store Gamma,2,698.0,CH,PW,Region B
2026-01-05,Store Delta,1,299.0,BR,PW,Region C
2026-01-05,Store Epsilon,1,599.0,BR,PW,Region D
2026-01-06,Store Alpha,1,599.0,ER,PW,Region A
2026-01-06,Store Beta,3,1047.0,CH,PW,Region B
"""

STOCK_CSV = """STORE_NAME,ITEM_DESCRIPTION,UNIT_MRP,SOH_QTY,MRP VALUE,Category,Brand Name,AGE_BUCKET,STOCK_AGE_DAYS
Store Alpha,Item A,299.0,2,598.0,CH,PW,31-60,45
Store Beta,Item B,349.0,1,349.0,CH,PW,0-30,15
Store Gamma,Item C,698.0,1,698.0,CH,PW,31-60,40
"""


class RC03WorkerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = writable_tmpdir()
        self.tmp = self._tmp

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _write_csv(self, content: str, name: str) -> Path:
        path = self.tmp / name
        path.write_text(content, encoding="utf-8")
        return path

    # ---------------------------------------------------------------- W01
    def test_intake_loads_valid_sales_csv(self):
        records = StoreDataIntakeWorker().load_sales_csv(self._write_csv(SALES_CSV, "sales.csv"))
        self.assertEqual(len(records), 7)
        self.assertEqual(records[0]["store_name"], "Store Alpha")
        self.assertEqual(records[0]["billing_date"], "2026-01-05")
        self.assertEqual(records[0]["mrp_value"], 899.0)

    def test_intake_loads_valid_stock_csv(self):
        records = StoreDataIntakeWorker().load_stock_csv(self._write_csv(STOCK_CSV, "stock.csv"))
        self.assertEqual(len(records), 3)
        self.assertEqual(records[0]["store_name"], "Store Alpha")
        self.assertEqual(records[0]["soh_qty"], 2)

    def test_intake_rejects_invalid_date(self):
        csv_text = """Billing Date,STORE_NAME,Quantity,MRP VALUE
not-a-date,Store One,1,100
"""
        with self.assertRaises(StoreDataValidationError):
            StoreDataIntakeWorker().load_sales_csv(self._write_csv(csv_text, "sales.csv"))

    def test_intake_rejects_missing_column(self):
        with self.assertRaises(StoreDataValidationError):
            StoreDataIntakeWorker().load_sales_csv(
                self._write_csv("Billing Date,STORE_NAME\n2026-01-05,One\n", "sales.csv")
            )

    # ---------------------------------------------------------------- W02
    def test_metrics_computation(self):
        worker = StorePerformanceMetricsWorker()
        sales = [
            {"store_name": "S01", "mrp_value": 1000.0, "quantity": 10, "transaction_count": 5},
            {"store_name": "S02", "mrp_value": 500.0, "quantity": 5, "transaction_count": 3},
        ]
        stock = []
        metrics = worker.compute(sales, stock)
        self.assertEqual(len(metrics), 2)
        s01 = next(m for m in metrics if m["store_name"] == "S01")
        self.assertEqual(s01["total_sales_value"], 1000.0)
        self.assertEqual(s01["asp"], 100.0)
        self.assertEqual(s01["transaction_count"], 1)  # each row = 1 transaction

    def test_metrics_with_stock(self):
        worker = StorePerformanceMetricsWorker()
        sales = [{"store_name": "S01", "mrp_value": 1000.0, "quantity": 10, "transaction_count": 5}]
        stock = [
            {"store_name": "S01", "mrp_value": 2000.0, "soh_qty": 10, "stock_items": 1, "stock_age_days": 30}
        ]
        metrics = worker.compute(sales, stock)
        s01 = metrics[0]
        self.assertEqual(s01["soh_value"], 2000.0)
        self.assertEqual(s01["avg_stock_age_days"], 30.0)
        self.assertEqual(s01["sales_to_soh_ratio"], 0.5)

    def test_classify_thresholds(self):
        worker = StorePerformanceMetricsWorker()
        self.assertEqual(worker.classify(100.0), "EXCELLENT")
        self.assertEqual(worker.classify(99.99), "GOOD")
        self.assertEqual(worker.classify(80.0), "GOOD")
        self.assertEqual(worker.classify(60.0), "AVERAGE")
        self.assertEqual(worker.classify(40.0), "POOR")
        self.assertEqual(worker.classify(30.0), "UNDERPERFORMING")

    def test_metrics_rejects_invalid_thresholds(self):
        with self.assertRaises(StorePerformanceMetricsError):
            StorePerformanceMetricsWorker({"excellent_min": 50, "good_min": 80, "average_min": 60, "poor_min": 40})

    # ---------------------------------------------------------------- W03
    def test_ranking_and_classification(self):
        worker = StoreRankingWorker()
        metrics = [
            {"store_name": "S01", "total_sales_value": 1000.0, "total_quantity": 10, "transaction_count": 5, "asp": 100.0, "soh_value": 0.0, "soh_qty": 0, "stock_items": 0, "avg_stock_age_days": 0.0, "sales_to_soh_ratio": 0.0},
            {"store_name": "S02", "total_sales_value": 500.0, "total_quantity": 5, "transaction_count": 3, "asp": 100.0, "soh_value": 0.0, "soh_qty": 0, "stock_items": 0, "avg_stock_age_days": 0.0, "sales_to_soh_ratio": 0.0},
            {"store_name": "S03", "total_sales_value": 2000.0, "total_quantity": 20, "transaction_count": 10, "asp": 100.0, "soh_value": 0.0, "soh_qty": 0, "stock_items": 0, "avg_stock_age_days": 0.0, "sales_to_soh_ratio": 0.0},
        ]
        thresholds = {"excellent_min": 100.0, "good_min": 80.0, "average_min": 60.0, "poor_min": 40.0}
        ranked = worker.rank(metrics, thresholds)
        self.assertEqual(len(ranked), 3)
        self.assertEqual(ranked[0]["store_name"], "S03")  # highest sales
        self.assertEqual(ranked[0]["rank"], 1)
        self.assertEqual(ranked[0]["performance_class"], "EXCELLENT")  # 2000/1166 = 171%
        # S02: 500/1166 = 42.9% -> POOR
        self.assertEqual(ranked[2]["performance_class"], "POOR")

    def test_ranking_rejects_empty(self):
        worker = StoreRankingWorker()
        with self.assertRaises(StoreRankingError):
            worker.rank([], {"excellent_min": 100, "good_min": 80, "average_min": 60, "poor_min": 40})

    # ---------------------------------------------------------------- W04
    def test_report_requires_traceability_fields_and_valid_reliability(self):
        worker = StoreReportingWorker()
        kwargs = dict(
            title="Store Performance Draft",
            reporting_period="2026-01",
            entity_scope="All stores",
            source_references=["sales.csv"],
            calculation="Store metrics from sales and stock data",
            output_type="DRAFT_STORE_PERFORMANCE_REPORT",
            limitations="Test only",
            validation_status="DRAFT_PENDING_REVIEW",
            reliability_level="MEDIUM_CONFIDENCE",
            content={"ok": True},
        )
        report = worker.build_report(**kwargs)
        self.assertEqual(report["report_status"], "DRAFT_PENDING_REVIEW")
        self.assertEqual(report["source_references"], ["sales.csv"])
        with self.assertRaises(StoreReportingError):
            worker.build_report(**{**kwargs, "source_references": []})
        with self.assertRaises(StoreReportingError):
            worker.build_report(**{**kwargs, "reliability_level": "CONFIDENT"})

    # ---------------------------------------------------------------- Role flow
    def test_role_agent_end_to_end_draft_flow(self):
        agent = StorePerformanceRoleAgent()
        self.assertEqual(agent.ROLE_ID, "RC03")
        self.assertEqual(agent.ROLE_NAME, "Store Performance")
        agent.load_sales_source(self._write_csv(SALES_CSV, "sales.csv"))
        self.assertEqual(len(agent.sales_records), 7)
        agent.load_stock_source(self._write_csv(STOCK_CSV, "stock.csv"))
        self.assertEqual(len(agent.stock_records), 3)
        result = agent.compute_store_metrics()
        self.assertEqual(result["summary"]["store_count"], 5)  # 5 unique stores in test CSV
        ranked = agent.rank_stores()
        self.assertEqual(len(ranked), 3)
        self.assertEqual(ranked[0]["rank"], 1)
        report = agent.build_draft_report(
            "2026-01", "All stores", "Dummy data; draft only."
        )
        self.assertEqual(report["report_status"], "DRAFT_PENDING_REVIEW")
        self.assertEqual(report["validation_status"], "DRAFT_PENDING_ROLE_AND_MANAGER_REVIEW")
        saved = agent.reporting.save_report(
            report, self.tmp / "outputs", "rc03_draft.json"
        )
        loaded = json.loads(saved.read_text(encoding="utf-8"))
        self.assertEqual(loaded["content"]["summary"]["store_count"], 3)


if __name__ == "__main__":
    unittest.main()
