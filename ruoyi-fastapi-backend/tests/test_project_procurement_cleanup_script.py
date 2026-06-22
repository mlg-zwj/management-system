import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class ProjectProcurementCleanupScriptTestCase(unittest.TestCase):
    def _read_project_script(self) -> str:
        return (PROJECT_ROOT / 'scripts' / 'clear_all_procurement_runtime_data.ps1').read_text(
            encoding='utf-8'
        )

    def _read_compat_script(self) -> str:
        return (PROJECT_ROOT / 'scripts' / 'clear_agent_and_erp_procurement_data.ps1').read_text(
            encoding='utf-8'
        )

    def test_project_script_requires_apply_for_committed_cleanup(self):
        content = self._read_project_script()

        self.assertIn('[switch]$Apply', content)
        self.assertIn('Final COMMIT is replaced with ROLLBACK', content)
        self.assertIn('No ERP SQL changes will be committed', content)
        self.assertIn('Re-run with -Apply to clear data', content)
        self.assertIn('ROLLBACK;', content)

    def test_project_script_runs_agent_purchase_and_warehouse_cleanup(self):
        content = self._read_project_script()

        self.assertIn('cleanup_procurement_orders.py', content)
        self.assertIn('--include-inquiries', content)
        self.assertIn('--confirm', content)
        self.assertIn('\u91c7\u8d2d\u6e05\u6570\u636e.sql', content)
        self.assertIn('\u4ed3\u5e93\u6e05\u6570\u636e.sql', content)
        self.assertIn('Invoke-PostgresSqlFile', content)

    def test_project_script_blocks_partial_committed_cleanup(self):
        content = self._read_project_script()

        self.assertIn(
            '$Apply -and ($SkipAgent -or $SkipErpPurchase -or $SkipWarehouse)',
            content,
        )
        self.assertIn(
            'Committed procurement cleanup must run as one ERP + Agent transaction',
            content,
        )

    def test_compat_script_delegates_to_project_cleanup(self):
        content = self._read_compat_script()

        self.assertIn('clear_all_procurement_runtime_data.ps1', content)
        self.assertIn('MySQL parameters are ignored', content)
        self.assertIn('& $NewScript @forward', content)


if __name__ == '__main__':
    unittest.main()
