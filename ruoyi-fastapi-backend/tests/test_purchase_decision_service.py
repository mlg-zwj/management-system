import sys
import types
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.exc import MissingGreenlet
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

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

loguru_stub = types.ModuleType('loguru')
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules['loguru'] = loguru_stub

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = loguru_stub.logger
sys.modules['utils.log_util'] = log_util_stub

pydantic_validation_stub = types.ModuleType('pydantic_validation_decorator')


def _passthrough_validator(*args, **kwargs):
    def decorator(func):
        return func

    return decorator


pydantic_validation_stub.NotBlank = _passthrough_validator
pydantic_validation_stub.Network = _passthrough_validator
pydantic_validation_stub.Pattern = _passthrough_validator
pydantic_validation_stub.Size = _passthrough_validator
pydantic_validation_stub.Xss = _passthrough_validator
sys.modules['pydantic_validation_decorator'] = pydantic_validation_stub

from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel
from module_admin.service.purchase_decision_service import PurchaseDecisionService


class PurchaseDecisionServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_build_status_label_uses_phase1_registry_labels(self):
        group = SimpleNamespace(group_status='reconfirm_required')

        result = PurchaseDecisionService._build_status_label(group)

        self.assertEqual(result, '待重新确认')

    async def test_confirm_group_decision_marks_group_confirmed(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=1,
            group_no='PG20260429001',
            supplier_id=9,
            supplier_name='供应商A',
            group_status='pending_delivery_confirm',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
        ):
            result = await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=1,
                payload=PurchaseDecisionConfirmModel(
                    deliveryRegion='青岛',
                    deliveryDate=datetime(2026, 5, 1, 8, 0, 0),
                    pricingMode='fixed_total',
                    finalConfirmedPrice=1234.5,
                    pricingRemark='按组总价',
                ),
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.group_id, 1)
        self.assertEqual(result.group_status, 'decision_confirmed')
        update_group.assert_awaited_once()

    async def test_get_group_detail_includes_group_supplier_candidates(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=5,
            group_no='PG20260511001',
            request_id=100,
            request_no='PR100',
            supplier_id=None,
            supplier_name=None,
            mold_no='M-100',
            receive_mode='company_warehouse',
            detail_count=1,
            total_quantity=2,
            total_amount=0,
            group_status='pending_supplier_confirm',
        )
        detail = SimpleNamespace(
            request_detail_id=501,
            material_no='GL-01',
            material_name='模架板',
            specification='20x30',
            part_name=None,
            group_quantity=2,
        )
        candidate = SimpleNamespace(
            id=9,
            partner_id=88,
            partner_name='供应商A',
            rank_no=1,
            total_score=95,
            status='pending',
            match_reason='命中规则#31',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[candidate]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 5)

        self.assertEqual(result.group_id, 5)
        self.assertEqual(len(result.details), 1)
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].partner_name, '供应商A')
        self.assertEqual(result.candidates[0].match_reason, '命中规则#31')

    async def test_get_group_detail_exposes_abnormal_status_fields(self):
        db = SimpleNamespace()
        group = SimpleNamespace(
            id=6,
            group_no='PG20260512001',
            request_id=101,
            request_no='PR101',
            supplier_id=None,
            supplier_name=None,
            mold_no='M-101',
            receive_mode='company_warehouse',
            detail_count=1,
            total_quantity=2,
            total_amount=0,
            group_status='pending_supplier_confirm',
            current_stage_code='supplier_decision',
            abnormal_flag=True,
            abnormal_reason='supplier_candidate_missing',
            frozen_flag=False,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseDecisionService.get_group_detail_services(db, 6)

        self.assertTrue(result.abnormal_flag)
        self.assertEqual(result.abnormal_reason, 'supplier_candidate_missing')
        self.assertEqual(result.current_stage_code, 'supplier_decision')

    async def test_confirm_group_decision_advances_group_to_place_order(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=15,
            group_no='PG20260509001',
            request_id=18,
            supplier_id=920201,
            group_status='pending_supplier_confirm',
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            frozen_flag=False,
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.UnifiedProcurementFlowService.build_group_flow_fields',
                return_value={
                    'current_stage_code': 'place_order',
                    'stage_snapshot': {'currentStageCode': 'place_order', 'nodes': []},
                    'abnormal_flag': False,
                    'abnormal_reason': None,
                    'abnormal_note': None,
                    'frozen_flag': False,
                },
            ) as build_flow,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
        ):
            await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=15,
                payload=PurchaseDecisionConfirmModel(
                    deliveryRegion='青岛',
                    deliveryDate=datetime(2026, 5, 20, 10, 0, 0),
                    pricingMode='fixed',
                    suggestedPrice=100,
                    finalConfirmedPrice=98,
                    pricingRemark='ok',
                ),
                operator_id=7,
                operator_name='采购员A',
            )

        build_flow.assert_called_once()
        update_dict = update_group.await_args.args[2]
        self.assertEqual(update_dict['current_stage_code'], 'place_order')
        self.assertEqual(update_dict['stage_snapshot']['currentStageCode'], 'place_order')
        self.assertFalse(update_dict['frozen_flag'])

    async def test_confirm_group_decision_keeps_group_no_after_commit_expiration(self):
        class ExpiringGroup:
            def __init__(self):
                self.id = 1
                self.supplier_id = 9
                self.supplier_name = '渚涘簲鍟咥'
                self.group_status = 'pending_delivery_confirm'
                self._expired = False

            def expire(self):
                self._expired = True

            @property
            def group_no(self):
                if self._expired:
                    raise MissingGreenlet(
                        "greenlet_spawn has not been called; can't call await_only() here."
                    )
                return 'PG20260429001'

        group = ExpiringGroup()

        async def expire_group_on_commit():
            group.expire()

        db = SimpleNamespace(commit=AsyncMock(side_effect=expire_group_on_commit), rollback=AsyncMock())

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ),
        ):
            result = await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=1,
                payload=PurchaseDecisionConfirmModel(
                    deliveryRegion='闈掑矝',
                    deliveryDate=datetime(2026, 5, 1, 8, 0, 0),
                    pricingMode='fixed_total',
                    finalConfirmedPrice=1234.5,
                    pricingRemark='鎸夌粍鎬讳环',
                ),
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.group_no, 'PG20260429001')
        db.commit.assert_awaited_once()

    async def test_create_purchase_order_from_group_rejects_missing_request(self):
        group = SimpleNamespace(
            id=19,
            request_id=48,
            request_no='PR202604300001',
            supplier_id=9,
            supplier_name='渚涘簲鍟咥',
            mold_id=3,
            mold_no='M-01',
            receive_mode='company_warehouse',
            total_quantity=10,
            total_amount=100,
            delivery_date=datetime(2026, 5, 1, 8, 0, 0),
            final_confirmed_price=1234.5,
            pricing_remark='鎸夌粍鎬讳环',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(),
            ) as list_group_details,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(),
            ) as create_orders,
        ):
            with self.assertRaisesRegex(ValueError, '采购申请'):
                await PurchaseDecisionService.create_purchase_order_from_group_services(
                    SimpleNamespace(),
                    group_id=19,
                    operator_id=7,
                    operator_name='tester',
                )

        list_group_details.assert_not_awaited()
        create_orders.assert_not_awaited()

    async def test_create_purchase_order_from_group_rejects_abnormal_group(self):
        group = SimpleNamespace(
            id=20,
            request_id=49,
            request_no='PR202605120001',
            supplier_id=9,
            supplier_name='渚涘簲鍟咥',
            mold_id=3,
            mold_no='M-02',
            receive_mode='company_warehouse',
            total_quantity=10,
            total_amount=100,
            delivery_date=datetime(2026, 5, 1, 8, 0, 0),
            final_confirmed_price=1234.5,
            pricing_remark='price missing',
            group_status='decision_confirmed',
            abnormal_flag=True,
            abnormal_reason='steel_price_missing',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=SimpleNamespace(id=49, request_no='PR202605120001')),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(),
            ) as list_group_details,
            patch(
                'module_admin.service.purchase_decision_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services',
                AsyncMock(),
            ) as create_orders,
        ):
            with self.assertRaisesRegex(ValueError, '异常'):
                await PurchaseDecisionService.create_purchase_order_from_group_services(
                    SimpleNamespace(),
                    group_id=20,
                    operator_id=7,
                    operator_name='tester',
                )

        list_group_details.assert_not_awaited()
        create_orders.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
