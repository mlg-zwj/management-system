import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from module_admin.service.work_order_db_bridge_service import WorkOrderDbBridgeService


class WorkOrderDbBridgeBoundaryTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_sync_skips_remote_write_when_bridge_disabled(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('WORK_ORDER_BRIDGE_ENABLED', None)

            result = await WorkOrderDbBridgeService.sync_work_orders([1001])

        self.assertFalse(result['enabled'])
        self.assertTrue(result['success'])
        self.assertEqual(result['attemptedCount'], 1)
        self.assertEqual(result['succeededCount'], 0)
        self.assertIn('工单桥接未启用', result['message'])

    def test_bridge_enabled_requires_explicit_truthy_value(self):
        for value in ('1', 'true', 'yes', 'y', 'on'):
            with self.subTest(value=value), patch.dict(os.environ, {'WORK_ORDER_BRIDGE_ENABLED': value}, clear=False):
                self.assertTrue(WorkOrderDbBridgeService._bridge_enabled())

        for value in ('', '0', 'false', 'no', 'off'):
            with self.subTest(value=value), patch.dict(os.environ, {'WORK_ORDER_BRIDGE_ENABLED': value}, clear=False):
                self.assertFalse(WorkOrderDbBridgeService._bridge_enabled())


if __name__ == '__main__':
    unittest.main()
