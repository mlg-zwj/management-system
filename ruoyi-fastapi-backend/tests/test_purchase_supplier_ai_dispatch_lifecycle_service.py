import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

from module_admin.service.purchase_supplier_ai_dispatch_lifecycle_service import (
    PurchaseSupplierAiDispatchLifecycleService,
)


class _ScalarRows:
    def __init__(self, rows=None, scalar=None):
        self.rows = rows or []
        self.scalar = scalar

    def all(self):
        return self.rows

    def scalars(self):
        return self

    def scalar_one_or_none(self):
        return self.scalar


class PurchaseSupplierAiDispatchLifecycleServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_close_dispatches_for_purchase_request_closes_dispatch_and_records_message(self):
        dispatch = SimpleNamespace(
            id=501,
            status='quote_pending',
            external_session_id='S-1',
            closed_at=None,
            closed_reason=None,
            updated_by=None,
            updated_at=None,
        )
        db = SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _ScalarRows([SimpleNamespace(id=41, group_no='SG-41')]),
                    _ScalarRows([SimpleNamespace(id=91, order_no='PO-91')]),
                    _ScalarRows([dispatch]),
                    _ScalarRows(scalar=4),
                ]
            ),
            add=Mock(),
        )

        closed_count = await PurchaseSupplierAiDispatchLifecycleService.close_dispatches_for_purchase_request(
            db,
            request_id=18,
            request_no='PR-18',
            closed_reason='设计订单删除',
            operator_id=7,
        )

        self.assertEqual(closed_count, 1)
        self.assertEqual(dispatch.status, 'closed')
        self.assertEqual(dispatch.closed_reason, '设计订单删除')
        self.assertEqual(dispatch.updated_by, 7)
        message = db.add.call_args.args[0]
        self.assertEqual(message.dispatch_id, 501)
        self.assertEqual(message.event_type, 'status_change')
        self.assertEqual(message.role, 'system')
        self.assertEqual(message.content, '设计订单删除')
        self.assertEqual(message.sequence_no, 5)
        self.assertEqual(message.payload['fromStatus'], 'quote_pending')
        self.assertEqual(message.payload['toStatus'], 'closed')

    async def test_close_non_selected_dispatches_for_source_only_closes_losers(self):
        dispatch = SimpleNamespace(
            id=601,
            status='quote_pending',
            external_session_id='S-2',
            closed_at=None,
            closed_reason=None,
            updated_by=None,
            updated_at=None,
        )
        db = SimpleNamespace(
            execute=AsyncMock(side_effect=[_ScalarRows([dispatch]), _ScalarRows(scalar=1)]),
            add=Mock(),
        )

        closed_count = await PurchaseSupplierAiDispatchLifecycleService.close_non_selected_dispatches_for_source(
            db,
            source_type='split_group',
            source_id=41,
            selected_supplier_id=88,
            source_no='SG-41',
            closed_reason='未中标/比价结束',
            operator_id=7,
        )

        self.assertEqual(closed_count, 1)
        self.assertEqual(dispatch.status, 'closed')
        self.assertEqual(dispatch.closed_reason, '未中标/比价结束')
        message = db.add.call_args.args[0]
        self.assertEqual(message.dispatch_id, 601)
        self.assertEqual(message.payload['fromStatus'], 'quote_pending')
        self.assertEqual(message.payload['toStatus'], 'closed')


if __name__ == '__main__':
    unittest.main()
