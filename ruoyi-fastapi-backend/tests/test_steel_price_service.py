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
from module_admin.dao.procure_price_dao import ProcurePriceDao
from module_admin.entity.vo.procure_price_vo import ProcurePriceQueryModel, ProcureSteelPriceModel
from module_admin.service.procure_price_service import ProcurePriceService


def _supplier_value(payload, key):
    return payload.get(key) if isinstance(payload, dict) else getattr(payload, key)


class ProcureSteelPriceServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_list_steel_prices_defaults_to_material_mark_order(self):
        db = SimpleNamespace()
        query = ProcurePriceQueryModel(pageNum=1, pageSize=10)

        with (
            patch.object(ProcurePriceDao, '_paginate', AsyncMock(return_value=SimpleNamespace(rows=[], total=0))) as paginate,
            patch.object(ProcurePriceDao, '_attach_steel_price_suppliers_to_rows', AsyncMock(return_value=[])),
        ):
            await ProcurePriceDao.list_steel_prices(db, query, is_page=True)

        statement = paginate.await_args.args[1]
        order_by = [str(item) for item in statement._order_by_clauses]
        self.assertIn('procure_steel_price.material_mark ASC NULLS LAST', order_by[0])
        self.assertIn('procure_steel_price.id DESC', order_by[1])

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

    async def test_add_steel_price_stores_material_mark_uppercase(self):
        db = SimpleNamespace(commit=AsyncMock())
        model = ProcureSteelPriceModel(
            material_mark=' cr12mov ',
            material_name='Cr12MoV',
            unit_price=Decimal('12.0000'),
            unit='kg',
            supplier_ids=[],
        )
        created = SimpleNamespace(
            id=88,
            material_mark='CR12MOV',
            material_name='Cr12MoV',
            unit_price=Decimal('12.0000'),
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
            ),
            patch.object(ProcurePriceService, '_record_approval', AsyncMock()),
        ):
            await ProcurePriceService.add_steel_price(db, model, 1)

        payload = add_price.await_args.args[1]
        self.assertEqual(_supplier_value(payload, 'material_mark'), 'CR12MOV')

    async def test_add_steel_price_rejects_material_missing_from_density_master(self):
        db = SimpleNamespace(
            rows=[SimpleNamespace(id=1, material_mark='P20')],
            commit=AsyncMock(),
        )
        model = ProcureSteelPriceModel(
            material_mark='CR12MOV',
            material_name='Cr12MoV',
            unit_price=Decimal('12.0000'),
            unit='kg',
            supplier_ids=[],
        )

        with patch(
            'module_admin.service.procure_price_service.ProcurePriceDao.add_steel_price',
            AsyncMock(),
        ) as add_price:
            with self.assertRaises(ServiceException) as context:
                await ProcurePriceService.add_steel_price(db, model, 1)

        self.assertEqual(context.exception.message, 'material mark is not maintained in density master')
        add_price.assert_not_awaited()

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

    async def test_approve_hardware_quote_price_updates_split_group_ready_for_order(self):
        db = SimpleNamespace(commit=AsyncMock(), flush=AsyncMock())
        approval = SimpleNamespace(id=8001, price_type='hardware', price_id=9001)
        price = SimpleNamespace(
            id=9001,
            unit_price=Decimal('12.50'),
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            effective_status='active',
            source_ref='split_group:41:detail:7101',
        )
        original_detail = SimpleNamespace(
            request_detail_id=7101,
            group_quantity=2,
            unit_price=None,
            total_price=0,
        )
        refreshed_detail = SimpleNamespace(
            request_detail_id=7101,
            group_quantity=2,
            unit_price=12.5,
            total_price=25.0,
            snapshot_supplier_id=920208,
            snapshot_supplier_name='Hardware Supplier',
        )
        group = SimpleNamespace(id=41, group_no='PG20260513041')

        with (
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.get_price_approval_by_id',
                AsyncMock(return_value=approval),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.edit_price_approval',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.get_hardware_price_by_id',
                AsyncMock(return_value=price),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.edit_hardware_price',
                AsyncMock(),
            ) as edit_hardware_price,
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(side_effect=[[original_detail], [refreshed_detail]]),
            ),
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.update_group_detail_price_snapshot',
                AsyncMock(),
            ) as update_detail_price,
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
        ):
            await ProcurePriceService.set_price_approval_status(db, 8001, 'approved', 'ok', user_id=7)

        hardware_update = edit_hardware_price.await_args.args[1]
        self.assertEqual(hardware_update['approval_status'], 'approved')
        update_detail_price.assert_awaited_once_with(
            db,
            group_id=41,
            request_detail_id=7101,
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            unit_price=12.5,
            total_price=25.0,
        )
        group_update = update_group.await_args.args[2]
        self.assertEqual(group_update['group_status'], 'decision_confirmed')
        self.assertEqual(group_update['split_status'], 'ready_order')
        self.assertEqual(group_update['final_confirmed_price'], 25.0)
        db.commit.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
