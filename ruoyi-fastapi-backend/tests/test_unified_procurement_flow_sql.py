import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class UnifiedProcurementFlowSqlTestCase(unittest.TestCase):
    def test_unified_flow_sql_contains_request_and_group_columns(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-09_unified_procurement_flow_kernel.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ALTER TABLE public.purchase_request', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS current_stage_code varchar(32)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS stage_snapshot jsonb', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS abnormal_flag boolean', content)
        self.assertIn('ALTER TABLE public.purchase_request_split_group', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS frozen_flag boolean', content)
        self.assertIn("UPDATE public.purchase_request SET current_stage_code = 'approval_confirm'", content)

    def test_unified_flow_sql_backfills_minimal_stage_snapshots(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-09_unified_procurement_flow_kernel.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('UPDATE public.purchase_request_split_group', content)
        self.assertIn("WHEN group_status = 'ordered' THEN 'follow_up'", content)
        self.assertIn('jsonb_build_object(', content)
        self.assertIn("'currentStageCode', current_stage_code", content)
        self.assertIn("'nodes', jsonb_build_array(", content)


if __name__ == '__main__':
    unittest.main()
