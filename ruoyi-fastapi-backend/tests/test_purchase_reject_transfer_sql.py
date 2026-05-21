import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchaseRejectTransferSqlTestCase(unittest.TestCase):
    def test_purchase_reject_transfer_sql_creates_task_tables(self):
        content = Path("sql/2026-05-14_purchase_supplier_reject_transfer.sql").read_text(encoding="utf-8")

        self.assertIn("CREATE TABLE IF NOT EXISTS public.purchase_reject_transfer_task", content)
        self.assertIn("CREATE TABLE IF NOT EXISTS public.purchase_reject_transfer_task_detail", content)
        self.assertIn("ALTER TABLE public.purchase_request_split_group", content)
        self.assertIn("source_group_id", content)
        self.assertIn("transfer_from_supplier_id", content)
        self.assertIn("pending_transfer", content)


if __name__ == "__main__":
    unittest.main()
