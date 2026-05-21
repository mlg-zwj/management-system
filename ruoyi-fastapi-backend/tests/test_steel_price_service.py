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
from module_admin.entity.vo.procure_price_vo import ProcureSteelPriceModel
from module_admin.service.procure_price_service import ProcurePriceService


def _supplier_value(payload, key):
    return payload.get(key) if isinstance(payload, dict) else getattr(payload, key)


class ProcureSteelPriceServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_steel_price_rejects_duplicate_material_and_price(self):
        db = SimpleNamespace(commit=AsyncMock())
        model = ProcureSteelPriceModel(
            material_mark='45#',
            material_name='45#',
            unit_price=Decimal('5.9000'),
            unit='kg',
            supplier_ids=[920216],
        )

        with (
            patch.object(
                ProcurePriceService,
                '_supplier_snapshot',
                AsyncMock(return_value=('S04.0416', 'Supplier A')),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.add_steel_price',
                AsyncMock(
                    return_value=SimpleNamespace(
                        id=88,
                        material_mark='45#',
                        material_name='45#',
                        unit_price=Decimal('5.9000'),
                        supplier_id=920216,
                        supplier_code='S04.0416',
                        supplier_name='Supplier A',
                    )
                ),
            ),
            patch.object(ProcurePriceService, '_record_approval', AsyncMock()),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.find_active_steel_price_by_material_and_price',
                AsyncMock(return_value=[SimpleNamespace(id=101)]),
                create=True,
            ),
        ):
            with self.assertRaises(ServiceException):
                await ProcurePriceService.add_steel_price(db, model, 1)

    async def test_add_steel_price_persists_multiple_supplier_bindings(self):
        db = SimpleNamespace(commit=AsyncMock())
        model = ProcureSteelPriceModel(
            material_mark='45#',
            material_name='45#',
            unit_price=Decimal('5.9000'),
            unit='kg',
            supplier_ids=[920216, 920202],
        )
        created = SimpleNamespace(
            id=88,
            material_mark='45#',
            material_name='45#',
            unit_price=Decimal('5.9000'),
            supplier_id=920216,
            supplier_code='S04.0416',
            supplier_name='Supplier A',
        )

        with (
            patch.object(
                ProcurePriceService,
                '_supplier_snapshot',
                AsyncMock(return_value=('S04.0416', 'Supplier A')),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.find_active_steel_price_by_material_and_price',
                AsyncMock(return_value=[]),
                create=True,
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.add_steel_price',
                AsyncMock(return_value=created),
            ) as add_price,
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.replace_steel_price_suppliers',
                AsyncMock(),
                create=True,
            ) as replace_bindings,
            patch.object(ProcurePriceService, '_record_approval', AsyncMock()),
        ):
            await ProcurePriceService.add_steel_price(db, model, 1)

        payload = add_price.await_args.args[1]
        self.assertEqual(_supplier_value(payload, 'supplier_id'), 920216)
        self.assertEqual(_supplier_value(payload, 'supplier_code'), 'S04.0416')
        self.assertEqual(_supplier_value(payload, 'supplier_name'), 'Supplier A')
        replace_bindings.assert_awaited_once()
        self.assertEqual(replace_bindings.await_args.kwargs['price_id'], 88)
        self.assertEqual(replace_bindings.await_args.kwargs['supplier_ids'], [920216, 920202])

    async def test_add_steel_price_allows_empty_supplier_list(self):
        db = SimpleNamespace(commit=AsyncMock())
        model = ProcureSteelPriceModel(
            material_mark='45#',
            material_name='45#',
            unit_price=Decimal('5.9000'),
            unit='kg',
            supplier_ids=[],
        )
        created = SimpleNamespace(
            id=88,
            material_mark='45#',
            material_name='45#',
            unit_price=Decimal('5.9000'),
            supplier_id=None,
            supplier_code=None,
            supplier_name=None,
        )

        with (
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.find_active_steel_price_by_material_and_price',
                AsyncMock(return_value=[]),
                create=True,
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.add_steel_price',
                AsyncMock(return_value=created),
            ) as add_price,
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.replace_steel_price_suppliers',
                AsyncMock(),
                create=True,
            ) as replace_bindings,
            patch.object(ProcurePriceService, '_record_approval', AsyncMock()),
        ):
            await ProcurePriceService.add_steel_price(db, model, 1)

        payload = add_price.await_args.args[1]
        self.assertIsNone(_supplier_value(payload, 'supplier_id'))
        self.assertIsNone(_supplier_value(payload, 'supplier_code'))
        self.assertIsNone(_supplier_value(payload, 'supplier_name'))
        replace_bindings.assert_awaited_once()
        self.assertEqual(replace_bindings.await_args.kwargs['supplier_ids'], [])
        self.assertIsNone(replace_bindings.await_args.kwargs['primary_supplier_id'])

    async def test_edit_steel_price_replaces_supplier_bindings(self):
        db = SimpleNamespace(commit=AsyncMock())
        original = SimpleNamespace(
            id=88,
            material_mark='45#',
            material_name='45#',
            unit_price=Decimal('5.8000'),
            supplier_id=920216,
            supplier_code='S04.0416',
            supplier_name='Supplier A',
        )
        model = ProcureSteelPriceModel(
            id=88,
            material_mark='45#',
            material_name='45#',
            unit_price=Decimal('5.9500'),
            unit='kg',
            supplier_ids=[920202, 920111],
        )

        with (
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.get_steel_price_by_id',
                AsyncMock(return_value=original),
            ),
            patch.object(
                ProcurePriceService,
                '_supplier_snapshot',
                AsyncMock(return_value=('S04.0417', 'Supplier B')),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.find_active_steel_price_by_material_and_price',
                AsyncMock(return_value=[]),
                create=True,
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.edit_steel_price',
                AsyncMock(),
            ) as edit_price,
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.replace_steel_price_suppliers',
                AsyncMock(),
                create=True,
            ) as replace_bindings,
            patch.object(ProcurePriceService, '_record_approval', AsyncMock()),
        ):
            await ProcurePriceService.edit_steel_price(db, model, 1)

        payload = edit_price.await_args.args[1]
        self.assertEqual(_supplier_value(payload, 'supplier_id'), 920202)
        self.assertEqual(_supplier_value(payload, 'supplier_code'), 'S04.0417')
        self.assertEqual(_supplier_value(payload, 'supplier_name'), 'Supplier B')
        replace_bindings.assert_awaited_once()
        self.assertEqual(replace_bindings.await_args.kwargs['price_id'], 88)
        self.assertEqual(replace_bindings.await_args.kwargs['supplier_ids'], [920202, 920111])


if __name__ == '__main__':
    unittest.main()
