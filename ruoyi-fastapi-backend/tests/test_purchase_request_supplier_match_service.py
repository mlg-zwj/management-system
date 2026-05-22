import sys
import types
import unittest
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

message_center_service_stub = types.ModuleType('module_admin.service.message_center_service')
message_center_service_stub.MessageCenterService = types.SimpleNamespace(create_business_trace=AsyncMock())
sys.modules['module_admin.service.message_center_service'] = message_center_service_stub

from module_admin.service.purchase_request_supplier_match_service import PurchaseRequestSupplierMatchService
from module_admin.entity.vo.purchase_request_supplier_candidate_vo import PurchaseRequestSupplierMatchResultModel


class PurchaseRequestSupplierMatchServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_build_match_rule_reason_keeps_grouping_without_supplier_binding(self):
        rule = SimpleNamespace(
            material_category='steel_plate',
            material_id=None,
            supplier_id=None,
            supplier_name=None,
            keyword_text='moldbase',
            is_exact=0,
            force_split=0,
            category_name='mold-base',
        )
        detail = SimpleNamespace(
            material_no='GL-01',
            material_name='moldbase plate',
            specification='100*100*20',
            part_name='A-part',
            remark=None,
            mold_no='M-01',
        )

        matched = PurchaseRequestSupplierMatchService._match_rule_keywords(detail, rule)
        reason = PurchaseRequestSupplierMatchService._build_match_rule_reason(
            rule,
            matched_keywords=matched,
            material_category='steel_plate',
        )

        self.assertIn('=', reason)
        self.assertIn('moldbase', reason)

    def test_build_match_rule_reason_uses_category_and_keyword_labels(self):
        rule = SimpleNamespace(material_category='steel_plate', material_id=None, force_split=0)

        reason = PurchaseRequestSupplierMatchService._build_match_rule_reason(
            rule,
            matched_keywords=['托板'],
            material_category='steel_plate',
        )

        self.assertEqual(reason, '分类=钢料，关键词=托板')

    def test_build_match_rule_reason_uses_fallback_label_for_other_rules(self):
        rule = SimpleNamespace(material_category='steel_plate', material_id=None, force_split=0)

        reason = PurchaseRequestSupplierMatchService._build_match_rule_reason(
            rule,
            matched_keywords=['fallback'],
            material_category='steel_plate',
        )

        self.assertEqual(reason, '分类=钢料，兜底规则=其它')

    def test_normalize_match_rule_reason_text_rewrites_legacy_reason(self):
        reason = PurchaseRequestSupplierMatchService._normalize_match_rule_reason_text(
            '命中供应商匹配规则；物料分类匹配；关键词命中:托板',
            'steel_plate',
        )

        self.assertEqual(reason, '分类=钢料，关键词=托板')

    async def test_build_candidate_map_does_not_use_split_rule_supplier_fields(self):
        detail = SimpleNamespace(
            id=11,
            request_id=1001,
            material_id=None,
            material_category='steel_plate',
            supplier_id=None,
            material_no='GL-01',
            material_name='moldbase plate',
            specification='100*100*20',
            part_name='A-part',
            remark=None,
            mold_no='M-01',
        )
        grouping_rule = SimpleNamespace(
            id=31,
            material_category='steel_plate',
            material_id=None,
            supplier_id=42,
            supplier_name='Rule Supplier',
            keyword_text='moldbase',
            is_exact=0,
            force_split=0,
            priority=1,
            start_date=None,
            end_date=None,
        )
        fallback_supplier = SimpleNamespace(id=7, partner_name='Fallback Supplier')

        with (
            patch(
                'module_admin.service.purchase_request_supplier_match_service.MaterialSupplierDao.get_active_by_material_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_request_supplier_match_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[grouping_rule]),
            ),
            patch.object(
                PurchaseRequestSupplierMatchService,
                '_get_active_supplier',
                AsyncMock(side_effect=AssertionError('split rule supplier fields should not be read')),
            ),
            patch.object(
                PurchaseRequestSupplierMatchService,
                '_list_active_suppliers',
                AsyncMock(return_value=[fallback_supplier]),
            ),
        ):
            candidate_map = await PurchaseRequestSupplierMatchService._build_candidate_map(SimpleNamespace(), detail)

        self.assertEqual(set(candidate_map), {7})
        self.assertEqual(candidate_map[7]['source_type_list'], ['supplier_master'])

    async def test_match_request_services_does_not_trigger_service_level_schema_patch(self):
        db = SimpleNamespace()
        detail = SimpleNamespace(id=11)

        with (
            patch(
                'module_admin.service.purchase_request_supplier_match_service.PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id',
                AsyncMock(return_value=[detail]),
            ),
            patch.object(
                PurchaseRequestSupplierMatchService,
                'match_request_detail_services',
                AsyncMock(
                    return_value=PurchaseRequestSupplierMatchResultModel(
                        request_id=1001,
                        request_detail_id=11,
                        matched_count=0,
                        message='No supplier candidates matched',
                    )
                ),
            ),
        ):
            result = await PurchaseRequestSupplierMatchService.match_request_services(db, request_id=1001)

        self.assertEqual(result.request_id, 1001)

    def test_sort_candidates_for_urgency_prioritizes_delivery_score(self):
        candidates = [
            {"partnerId": 1, "partnerName": "Cheap", "priceScore": 95, "deliveryScore": 60, "totalScore": 155},
            {"partnerId": 2, "partnerName": "Fast", "priceScore": 80, "deliveryScore": 95, "totalScore": 150},
        ]

        sorted_rows = PurchaseRequestSupplierMatchService._sort_candidates_for_urgency(candidates, urgency_level='urgent')

        self.assertEqual(sorted_rows[0]["partnerName"], "Fast")


if __name__ == '__main__':
    unittest.main()
