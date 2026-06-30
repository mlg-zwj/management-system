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
from module_admin.entity.vo.procure_price_vo import (
    ProcurePriceNegotiationSubmitModel,
    ProcurePriceQueryModel,
    ProcureSteelPriceModel,
)
from module_admin.service.procure_price_service import ProcurePriceService


def _supplier_value(payload, key):
    return payload.get(key) if isinstance(payload, dict) else getattr(payload, key)


class ProcureSteelPriceServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_split_group_quote_source_ref_must_be_strict(self):
        self.assertEqual(
            ProcurePriceService._split_group_quote_ref_parts('split_group:41:detail:7101'),
            (41, 7101),
        )
        self.assertIsNone(ProcurePriceService._split_group_quote_ref_parts('split_group:41'))
        self.assertIsNone(ProcurePriceService._split_group_quote_ref_parts('split_group:41:foo:7101'))

    async def test_split_group_quote_sync_waits_for_all_group_details(self):
        price = SimpleNamespace(
            id=9001,
            source_type='split_group_quote',
            source_ref='split_group:41:detail:7101',
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            approval_status='approved',
            effective_status='active',
            unit_price=Decimal('12.50'),
            expire_date=None,
        )
        approval = SimpleNamespace(status='approved')
        db = SimpleNamespace(
            execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [(approval, price)])),
        )

        with (
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=SimpleNamespace(id=41, request_id=5001)),
            ),
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(
                    return_value=[
                        SimpleNamespace(request_detail_id=7101, group_quantity=1),
                        SimpleNamespace(request_detail_id=7102, group_quantity=1),
                    ]
                ),
            ),
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
        ):
            await ProcurePriceService._sync_split_group_quote_after_price_approval(db, price, user_id=7)

        update_group.assert_not_awaited()

    async def test_split_group_quote_sync_restores_group_after_all_details_approved(self):
        price_a = SimpleNamespace(
            id=9001,
            source_type='split_group_quote',
            source_ref='split_group:41:detail:7101',
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            approval_status='approved',
            effective_status='active',
            unit_price=Decimal('12.50'),
            expire_date=None,
            updated_at=None,
            created_at=None,
        )
        price_b = SimpleNamespace(
            id=9002,
            source_type='split_group_quote',
            source_ref='split_group:41:detail:7102',
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            approval_status='approved',
            effective_status='active',
            unit_price=Decimal('5.00'),
            expire_date=None,
            updated_at=None,
            created_at=None,
        )
        approval = SimpleNamespace(status='approved')
        db = SimpleNamespace(
            execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [(approval, price_a), (approval, price_b)])),
        )

        with (
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(
                    return_value=SimpleNamespace(
                        id=41,
                        request_id=5001,
                        order_id=None,
                        delivery_date='2026-07-15',
                        abnormal_flag=True,
                        abnormal_reason='hardware_price_missing',
                        abnormal_note='missing price',
                    )
                ),
            ),
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(
                    return_value=[
                        SimpleNamespace(request_detail_id=7101, group_quantity=2),
                        SimpleNamespace(request_detail_id=7102, group_quantity=3),
                    ]
                ),
            ),
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.update_group_detail_price_snapshot',
                AsyncMock(),
            ) as update_detail_price,
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestDetailDao.edit_purchase_request_detail_dao',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.procure_price_service.PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected',
                AsyncMock(),
            ),
        ):
            await ProcurePriceService._sync_split_group_quote_after_price_approval(db, price_a, user_id=7)

        update_group.assert_awaited_once()
        payload = update_group.await_args.args[2]
        self.assertEqual(payload['group_status'], 'decision_confirmed')
        self.assertEqual(payload['supplier_id'], 920208)
        self.assertEqual(payload['final_confirmed_price'], Decimal('40.00'))
        self.assertFalse(payload['abnormal_flag'])
        self.assertIsNone(payload['abnormal_reason'])
        self.assertEqual(update_detail_price.await_count, 2)

    async def test_clear_quote_generated_hardware_prices_uses_source_limited_delete(self):
        db = SimpleNamespace(commit=AsyncMock())
        row = SimpleNamespace(
            id=9001,
            material_no='GP-20-120',
            material_name='Guide Pin',
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            unit_price=Decimal('12.5000'),
        )

        with (
            patch.object(
                ProcurePriceDao,
                'list_quote_generated_hardware_prices',
                AsyncMock(return_value=[row]),
            ) as list_generated,
            patch.object(ProcurePriceService, '_record_approval', AsyncMock()) as record_approval,
            patch.object(
                ProcurePriceDao,
                'delete_quote_generated_hardware_prices',
                AsyncMock(),
            ) as delete_generated,
        ):
            result = await ProcurePriceService.delete_quote_generated_hardware_prices(
                db,
                source_ref='split_group:41:detail:7101',
                user_id=7,
            )

        self.assertEqual(result.deleted_count, 1)
        list_generated.assert_awaited_once_with(db, source_ref='split_group:41:detail:7101')
        delete_generated.assert_awaited_once_with(db, [9001], user_id=7)
        record_approval.assert_awaited_once()
        self.assertEqual(record_approval.await_args.kwargs['apply_reason'], 'clear quote generated hardware price')
        db.commit.assert_awaited_once()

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
        approval = SimpleNamespace(
            id=8001,
            price_type='hardware',
            price_id=9001,
            action_type='create',
            after_price=Decimal('12.50'),
        )
        price = SimpleNamespace(
            id=9001,
            unit_price=Decimal('12.50'),
            material_no='GP-20-120',
            material_name='Guide Pin',
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            effective_status='active',
            source_type='split_group_quote',
            source_ref='split_group:41:detail:7101',
        )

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
                'module_admin.service.procure_price_service.ProcurePriceDao.deactivate_replaced_hardware_prices',
                AsyncMock(),
            ) as deactivate_replaced_hardware_prices,
        ):
            await ProcurePriceService.set_price_approval_status(db, 8001, 'approved', 'ok', user_id=7)

        hardware_update = edit_hardware_price.await_args.args[1]
        self.assertEqual(hardware_update['approval_status'], 'approved')
        self.assertEqual(hardware_update['unit_price'], Decimal('12.50'))
        self.assertIsNotNone(hardware_update['expire_date'])
        self.assertEqual(deactivate_replaced_hardware_prices.await_args.kwargs['current_id'], 9001)
        self.assertEqual(deactivate_replaced_hardware_prices.await_args.kwargs['source_type'], 'split_group_quote')
        db.commit.assert_awaited_once()

    async def test_submit_negotiated_price_creates_pending_price_approval(self):
        db = SimpleNamespace(commit=AsyncMock())
        price = SimpleNamespace(
            id=9001,
            material_no='GP-20-120',
            material_name='Guide Pin',
            supplier_id=920208,
            supplier_name='Hardware Supplier',
            unit_price=Decimal('12.5000'),
        )

        with (
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.get_hardware_price_by_id',
                AsyncMock(return_value=price),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.add_price_approval',
                AsyncMock(return_value=SimpleNamespace(id=8002)),
            ) as add_price_approval,
        ):
            result = await ProcurePriceService.submit_negotiated_price_approvals(
                db,
                ProcurePriceNegotiationSubmitModel(
                    lines=[
                        {
                            'priceId': 9001,
                            'priceType': 'hardware',
                            'negotiatedPrice': '11.8000',
                            'remark': 'after negotiation',
                        }
                    ]
                ),
                user_id=7,
            )

        self.assertEqual(result.approval_count, 1)
        self.assertEqual(result.approval_ids, [8002])
        approval_model = add_price_approval.await_args.args[1]
        self.assertEqual(approval_model.price_type, 'hardware')
        self.assertEqual(approval_model.price_id, 9001)
        self.assertEqual(approval_model.action_type, 'update')
        self.assertEqual(approval_model.before_price, Decimal('12.5000'))
        self.assertEqual(approval_model.after_price, Decimal('11.8000'))
        self.assertEqual(approval_model.apply_reason, 'after negotiation')
        self.assertEqual(approval_model.status, 'pending')
        db.commit.assert_awaited_once()

    async def test_approve_steel_negotiated_price_updates_master_price(self):
        db = SimpleNamespace(commit=AsyncMock(), flush=AsyncMock())
        approval = SimpleNamespace(
            id=8003,
            price_type='steel',
            price_id=77,
            action_type='update',
            after_price=Decimal('5.7000'),
        )
        price = SimpleNamespace(
            id=77,
            material_mark='45#',
            material_name='45#',
            supplier_id=920216,
            supplier_name='Supplier A',
            unit_price=Decimal('6.1000'),
            effective_status='active',
            approval_status='approved',
        )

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
                'module_admin.service.procure_price_service.ProcurePriceDao.get_steel_price_by_id',
                AsyncMock(return_value=price),
            ),
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.edit_steel_price',
                AsyncMock(),
            ) as edit_steel_price,
            patch(
                'module_admin.service.procure_price_service.ProcurePriceDao.deactivate_replaced_steel_prices',
                AsyncMock(),
            ) as deactivate_replaced_steel_prices,
        ):
            await ProcurePriceService.set_price_approval_status(db, 8003, 'approved', 'ok', user_id=7)

        steel_update = edit_steel_price.await_args.args[1]
        self.assertEqual(steel_update['unit_price'], Decimal('5.7000'))
        self.assertEqual(steel_update['approval_status'], 'approved')
        self.assertEqual(steel_update['effective_status'], 'active')
        self.assertIsNotNone(steel_update['expire_date'])
        self.assertEqual(deactivate_replaced_steel_prices.await_args.kwargs['current_id'], 77)
        db.commit.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
