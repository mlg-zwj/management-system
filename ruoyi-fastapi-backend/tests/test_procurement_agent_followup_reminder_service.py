import sys
import types
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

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

from module_admin.service.procurement_agent_followup_reminder_service import (
    ProcurementAgentFollowupReminderService,
)


class _ScalarRows:
    def __init__(self, rows=None, scalar=None):
        self.rows = rows or []
        self.scalar = scalar

    def all(self):
        return self.rows

    def scalars(self):
        return self

    def first(self):
        return self.rows[0] if self.rows else None

    def scalar_one_or_none(self):
        return self.scalar


class ProcurementAgentFollowupReminderServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_scan_pre_delivery_exception_followups_creates_and_updates_dispatches(self):
        db = SimpleNamespace(commit=AsyncMock())
        rows = [
            SimpleNamespace(order_id=200, supplier_id=88),
            SimpleNamespace(order_id=201, supplier_id=89),
        ]

        with (
            patch.object(
                ProcurementAgentFollowupReminderService,
                '_fetch_order_candidates',
                AsyncMock(return_value=rows),
            ),
            patch.object(
                ProcurementAgentFollowupReminderService,
                '_upsert_followup_dispatch',
                AsyncMock(side_effect=['created', 'updated']),
            ),
        ):
            result = await ProcurementAgentFollowupReminderService.scan_pre_delivery_exception_followups(
                db,
                days_before=1,
            )

        self.assertEqual(result['eventType'], 'pre_delivery_exception_check')
        self.assertEqual(result['scanned'], 2)
        self.assertEqual(result['created'], 1)
        self.assertEqual(result['updated'], 1)
        db.commit.assert_awaited_once()

    async def test_upsert_followup_dispatch_creates_dispatch_and_message(self):
        added = []

        async def flush():
            if added and getattr(added[0], 'id', None) is None:
                added[0].id = 900

        db = SimpleNamespace(
            execute=AsyncMock(side_effect=[_ScalarRows([]), _ScalarRows(scalar=0)]),
            add=Mock(side_effect=lambda item: added.append(item)),
            flush=AsyncMock(side_effect=flush),
        )
        row = SimpleNamespace(
            order_id=200,
            order_no='PO-200',
            supplier_id=88,
            supplier_name='供应商A',
            due_at=datetime(2026, 6, 11, 9, 0),
            ordered_qty=5,
            delivery_qty=2,
        )

        result = await ProcurementAgentFollowupReminderService._upsert_followup_dispatch(
            db,
            row=row,
            event_type='shipment_due_check',
            dispatch_status='shipment_due_pending',
            message='请确认是否已发货',
            now=datetime(2026, 6, 10, 9, 0),
            operator_id=7,
        )

        self.assertEqual(result, 'created')
        self.assertEqual(len(added), 2)
        dispatch = added[0]
        message = added[1]
        self.assertEqual(dispatch.id, 900)
        self.assertEqual(dispatch.source_type, 'purchase_order')
        self.assertEqual(dispatch.source_id, 200)
        self.assertEqual(dispatch.supplier_id, 88)
        self.assertEqual(dispatch.stage, 'followup')
        self.assertEqual(dispatch.status, 'shipment_due_pending')
        self.assertEqual(dispatch.payload['pendingDeliveryQty'], 3)
        self.assertEqual(message.dispatch_id, 900)
        self.assertEqual(message.event_type, 'shipment_due_check')
        self.assertEqual(message.role, 'procurement')


if __name__ == '__main__':
    unittest.main()
