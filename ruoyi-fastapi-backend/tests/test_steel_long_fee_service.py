import sys
import types
import unittest
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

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

from exceptions.exception import ServiceException
from module_admin.entity.vo.procure_price_vo import ProcureSteelLongFeeRuleModel
from module_admin.service.procure_price_service import ProcurePriceService


class ProcureSteelLongFeeRuleServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_rule_rejects_overlapping_ranges(self):
        db = SimpleNamespace()
        model = ProcureSteelLongFeeRuleModel(
            supplier_id=12,
            material_mark='TOOL0X44',
            length_start=500,
            length_end=600,
            fee_price=Decimal('67'),
        )

        with (
            patch.object(ProcurePriceService, '_supplier_snapshot', AsyncMock(return_value=('S02.0030', 'Supplier A'))),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.find_active_overlapping_steel_long_fee_rules',
                AsyncMock(return_value=[SimpleNamespace(id=8)]),
            ),
        ):
            with self.assertRaises(ServiceException):
                await ProcurePriceService.add_steel_long_fee_rule(db, model, 1)

    async def test_add_rule_fills_supplier_snapshot_before_create(self):
        db = SimpleNamespace(commit=AsyncMock())
        model = ProcureSteelLongFeeRuleModel(
            supplier_id=12,
            material_mark='TOOL0X44',
            length_start=500,
            length_end=600,
            fee_price=Decimal('67'),
        )
        created = SimpleNamespace(
            id=5,
            material_mark='TOOL0X44',
            supplier_id=12,
            supplier_name='Supplier A',
            fee_price=Decimal('67'),
        )

        with (
            patch.object(ProcurePriceService, '_supplier_snapshot', AsyncMock(return_value=('S02.0030', 'Supplier A'))),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.find_active_overlapping_steel_long_fee_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.add_steel_long_fee_rule',
                AsyncMock(return_value=created),
            ) as add_rule,
            patch(
                'module_admin.service.procure_price_service.ProcurePriceService._record_approval',
                AsyncMock(),
            ),
        ):
            await ProcurePriceService.add_steel_long_fee_rule(db, model, 1)

        payload = add_rule.await_args.args[1]
        self.assertEqual(payload.supplier_code, 'S02.0030')
        self.assertEqual(payload.supplier_name, 'Supplier A')

    async def test_add_rule_stores_material_mark_uppercase(self):
        db = SimpleNamespace(commit=AsyncMock())
        model = ProcureSteelLongFeeRuleModel(
            supplier_id=12,
            material_mark=' cr12mov ',
            length_start=500,
            length_end=600,
            fee_price=Decimal('67'),
        )
        created = SimpleNamespace(
            id=5,
            material_mark='CR12MOV',
            supplier_id=12,
            supplier_name='Supplier A',
            fee_price=Decimal('67'),
        )

        with (
            patch.object(ProcurePriceService, '_supplier_snapshot', AsyncMock(return_value=('S02.0030', 'Supplier A'))),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.find_active_overlapping_steel_long_fee_rules',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.add_steel_long_fee_rule',
                AsyncMock(return_value=created),
            ) as add_rule,
            patch(
                'module_admin.service.procure_price_service.ProcurePriceService._record_approval',
                AsyncMock(),
            ),
        ):
            await ProcurePriceService.add_steel_long_fee_rule(db, model, 1)

        payload = add_rule.await_args.args[1]
        self.assertEqual(payload.material_mark, 'CR12MOV')

    async def test_add_rule_rejects_material_missing_from_density_master(self):
        db = SimpleNamespace(
            rows=[SimpleNamespace(id=1, material_mark='P20')],
            commit=AsyncMock(),
        )
        model = ProcureSteelLongFeeRuleModel(
            supplier_id=12,
            material_mark='CR12MOV',
            length_start=500,
            length_end=600,
            fee_price=Decimal('67'),
        )

        with (
            patch.object(ProcurePriceService, '_supplier_snapshot', AsyncMock(return_value=('S02.0030', 'Supplier A'))),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.add_steel_long_fee_rule',
                AsyncMock(),
            ) as add_rule,
        ):
            with self.assertRaises(ServiceException) as context:
                await ProcurePriceService.add_steel_long_fee_rule(db, model, 1)

        self.assertEqual(context.exception.message, 'material mark is not maintained in density master')
        add_rule.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
