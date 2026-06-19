import sys
import types
import unittest
from datetime import datetime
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

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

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

from module_admin.service.purchase_decision_service import PurchaseDecisionService


def build_group(**overrides):
    values = {
        'id': 41,
        'group_no': 'SG-41',
        'request_id': 18,
        'request_no': 'PR-18',
        'supplier_id': None,
        'supplier_name': None,
        'group_uid': 'SG-41',
        'biz_type': 'steel_plate',
        'category_name': '钢料',
        'mold_id': None,
        'mold_no': 'M-01',
        'receive_mode': 'company_warehouse',
        'receive_site_id': None,
        'receive_site_name': None,
        'receive_site_type': None,
        'receive_address_snapshot': None,
        'detail_count': 2,
        'total_quantity': 2,
        'total_amount': 0,
        'delivery_date': datetime(2026, 6, 30),
        'pricing_mode': None,
        'suggested_price': None,
        'final_confirmed_price': None,
        'pricing_remark': None,
        'group_status': 'pending_supplier_confirm',
        'current_stage_code': None,
        'abnormal_flag': False,
        'abnormal_reason': None,
        'abnormal_note': None,
        'frozen_flag': False,
        'order_no': None,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class PurchaseDecisionRoutePreviewServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_route_preview_logic_is_owned_by_route_preview_service(self):
        decision_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_service.py'
        ).read_text(encoding='utf-8')
        route_service = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_decision_route_preview_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('PurchaseDecisionRoutePreviewService.preview_group_route_services', decision_service)
        for marker in [
            "route_status='direct_award'",
            "route_status = 'inquiry_required'",
            "blocked_reason='empty_supplier_pool'",
            'PurchaseDecisionRouteSupplierModel(',
        ]:
            self.assertNotIn(marker, decision_service)
            self.assertIn(marker, route_service)

    async def _preview_with_pricing(self, pricing_by_supplier, group=None):
        group = group or build_group()
        details = [
            SimpleNamespace(request_detail_id=701, material_name='钢料A'),
            SimpleNamespace(request_detail_id=702, material_name='钢料B'),
        ]
        candidates = [
            SimpleNamespace(id=1, partner_id=920216, partner_name='供应商A', rank_no=1),
            SimpleNamespace(id=2, partner_id=920208, partner_name='供应商B', rank_no=2),
        ]

        async def resolve_group_pricing(_db, _group, _details, preview_supplier_id=None):
            return pricing_by_supplier[int(preview_supplier_id)]

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details',
                AsyncMock(return_value=details),
            ),
            patch.object(
                PurchaseDecisionService,
                '_get_or_rebuild_group_candidates',
                AsyncMock(return_value=candidates),
            ),
            patch.object(
                PurchaseDecisionService,
                '_resolve_group_pricing',
                AsyncMock(side_effect=resolve_group_pricing),
            ),
        ):
            return await PurchaseDecisionService.preview_group_route_services(
                db=SimpleNamespace(),
                group_id=41,
                supplier_ids=[920216, 920208],
            )

    async def test_preview_returns_direct_award_for_fully_priced_supplier(self):
        result = await self._preview_with_pricing(
            {
                920216: {
                    'group_total_amount': 200,
                    'detail_rows': [
                        {'request_detail_id': 701, 'unit_price': 10, 'total_price': 100},
                        {'request_detail_id': 702, 'unit_price': 10, 'total_price': 100},
                    ],
                },
                920208: {
                    'group_total_amount': 180,
                    'detail_rows': [
                        {'request_detail_id': 701, 'unit_price': 9, 'total_price': 90},
                        {'request_detail_id': 702, 'unit_price': 9, 'total_price': 90},
                    ],
                },
            }
        )

        self.assertEqual(result.route_status, 'direct_award')
        self.assertEqual(result.price_status, 'priced')
        self.assertEqual(result.recommended_supplier_id, 920208)
        self.assertEqual(result.final_confirmed_price, 180)
        self.assertEqual(result.decision_payload['supplierId'], 920208)

    async def test_preview_returns_inquiry_required_when_no_supplier_has_price(self):
        result = await self._preview_with_pricing(
            {
                920216: {
                    'group_total_amount': None,
                    'detail_rows': [
                        {'request_detail_id': 701, 'unit_price': None, 'total_price': 0},
                        {'request_detail_id': 702, 'unit_price': None, 'total_price': 0},
                    ],
                },
                920208: {
                    'group_total_amount': None,
                    'detail_rows': [
                        {'request_detail_id': 701, 'unit_price': None, 'total_price': 0},
                        {'request_detail_id': 702, 'unit_price': None, 'total_price': 0},
                    ],
                },
            }
        )

        self.assertEqual(result.route_status, 'inquiry_required')
        self.assertEqual(result.price_status, 'unpriced')
        self.assertTrue(result.should_dispatch_quote)

    async def test_preview_returns_manual_review_when_price_is_partial(self):
        result = await self._preview_with_pricing(
            {
                920216: {
                    'group_total_amount': None,
                    'detail_rows': [
                        {'request_detail_id': 701, 'unit_price': 10, 'total_price': 100},
                        {'request_detail_id': 702, 'unit_price': None, 'total_price': 0},
                    ],
                },
                920208: {
                    'group_total_amount': None,
                    'detail_rows': [
                        {'request_detail_id': 701, 'unit_price': None, 'total_price': 0},
                        {'request_detail_id': 702, 'unit_price': None, 'total_price': 0},
                    ],
                },
            }
        )

        self.assertEqual(result.route_status, 'manual_review')
        self.assertEqual(result.price_status, 'partial_priced')
        self.assertTrue(result.should_dispatch_quote)
        self.assertEqual(result.partial_supplier_count, 1)

    async def test_preview_blocks_ordered_group(self):
        with patch(
            'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
            AsyncMock(return_value=build_group(group_status='ordered', order_no='PO-1')),
        ):
            result = await PurchaseDecisionService.preview_group_route_services(
                db=SimpleNamespace(),
                group_id=41,
                supplier_ids=[920216],
            )

        self.assertEqual(result.route_status, 'blocked')
        self.assertEqual(result.blocked_reason, 'ordered')


if __name__ == '__main__':
    unittest.main()
