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

from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup, PurchaseRequestSplitGroupDetail
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao


class _FakeScalarResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows

    def first(self):
        return self._rows[0] if self._rows else None


class _FakeMappingResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return _FakeScalarResult(self._rows)

    def scalar_one_or_none(self):
        return self._rows[0] if self._rows else None


class _FakeDb:
    def __init__(self, rows=None):
        self.execute = AsyncMock(return_value=_FakeScalarResult(rows or []))


class _FakeWorkDb:
    def __init__(self):
        self.added = []
        self._flush_id = 100
        self.commit = AsyncMock()
        self.execute = AsyncMock(side_effect=self._execute)

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        for obj in self.added:
            if isinstance(obj, PurchaseRequestSplitGroup) and getattr(obj, 'id', None) is None:
                obj.id = self._flush_id
                self._flush_id += 1

    async def _execute(self, statement):
        statement_text = str(statement)
        if 'FROM purchase_request_split_group' in statement_text and 'ORDER BY purchase_request_split_group.group_no DESC' in statement_text:
            return _FakeMappingResult([])
        return _FakeScalarResult([])


class PurchaseRequestSplitGroupDaoTestCase(unittest.IsolatedAsyncioTestCase):
    def test_build_group_snapshot_uses_in_memory_values(self):
        group = SimpleNamespace(id=12, group_no='PG20260430001')

        snapshot = PurchaseRequestSplitGroupDao._build_group_snapshot(group)

        self.assertEqual(snapshot, {'id': 12, 'group_no': 'PG20260430001'})

    async def test_list_group_rows_does_not_trigger_schema_patch(self):
        db = _FakeDb([])
        result = await PurchaseRequestSplitGroupDao.list_group_rows(db)
        self.assertEqual(result, [])

    async def test_get_group_by_id_does_not_trigger_schema_patch(self):
        db = _FakeDb([])
        result = await PurchaseRequestSplitGroupDao.get_group_by_id(db, 11)
        self.assertIsNone(result)

    async def test_replace_request_groups_seeds_unified_supplier_decision_stage(self):
        db = _FakeWorkDb()

        with patch(
            'module_admin.dao.purchase_request_split_group_dao.UnifiedProcurementFlowService.build_group_flow_fields',
            return_value={
                'current_stage_code': 'supplier_decision',
                'stage_snapshot': {'currentStageCode': 'supplier_decision', 'nodes': []},
                'abnormal_flag': False,
                'abnormal_reason': None,
                'abnormal_note': None,
                'frozen_flag': False,
            },
        ):
            await PurchaseRequestSplitGroupDao.replace_request_groups(
                db,
                request_id=18,
                groups=[
                    {
                        'supplier_id': 920201,
                        'supplier_name': '供应商A',
                        'mold_id': 33,
                        'mold_no': 'M-01',
                        'detail_count': 1,
                        'total_quantity': 2,
                        'total_amount': 88,
                        'request_nos': ['PR18'],
                        'details': [
                            {
                                'request_detail_id': 501,
                                'remaining_quantity': 2,
                                'supplier_id': 920201,
                                'supplier_name': '供应商A',
                                'receive_mode': 'company_warehouse',
                            }
                        ],
                    }
                ],
                operator_id=7,
            )

        created_group = next(obj for obj in db.added if isinstance(obj, PurchaseRequestSplitGroup))
        self.assertEqual(created_group.current_stage_code, 'supplier_decision')
        self.assertEqual(created_group.stage_snapshot['currentStageCode'], 'supplier_decision')
        self.assertFalse(created_group.frozen_flag)
        created_detail = next(obj for obj in db.added if isinstance(obj, PurchaseRequestSplitGroupDetail))
        self.assertIsNone(created_detail.steel_base_unit_price)
        self.assertIsNone(created_detail.steel_long_fee_rule_id)
        self.assertIsNone(created_detail.steel_long_fee_price)

    async def test_replace_request_groups_allows_missing_supplier_and_mold_snapshots(self):
        db = _FakeWorkDb()

        with patch(
            'module_admin.dao.purchase_request_split_group_dao.UnifiedProcurementFlowService.build_group_flow_fields',
            return_value={
                'current_stage_code': 'supplier_decision',
                'stage_snapshot': {'currentStageCode': 'supplier_decision', 'nodes': []},
                'abnormal_flag': False,
                'abnormal_reason': None,
                'abnormal_note': None,
                'frozen_flag': False,
            },
        ):
            await PurchaseRequestSplitGroupDao.replace_request_groups(
                db,
                request_id=19,
                groups=[
                    {
                        'group_uid': 'MS-19-501',
                        'biz_type': 'steel_plate',
                        'category_name': '模架',
                        'match_rule_ids': [31],
                        'split_status': 'pending_supplier_decision',
                        'group_name': '钢料-模架',
                        'supplier_id': None,
                        'supplier_name': None,
                        'mold_id': None,
                        'mold_no': 'M-19',
                        'detail_count': 1,
                        'total_quantity': 2,
                        'total_amount': 0,
                        'request_nos': ['PR19'],
                        'details': [
                            {
                                'request_detail_id': 501,
                                'remaining_quantity': 2,
                                'supplier_id': None,
                                'supplier_name': None,
                                'receive_mode': 'company_warehouse',
                                'material_no': 'GL-01',
                                'material_name': '模架板',
                                'specification': '10x20',
                                'material_mark': 'P20',
                                'match_keyword': '模架',
                                'match_rule_id': 31,
                                'match_reason': '命中关键字: 模架',
                            }
                        ],
                    }
                ],
                operator_id=7,
            )

        created_group = next(obj for obj in db.added if isinstance(obj, PurchaseRequestSplitGroup))
        created_detail = next(obj for obj in db.added if not isinstance(obj, PurchaseRequestSplitGroup))
        self.assertIsNone(created_group.supplier_id)
        self.assertIsNone(created_group.mold_id)
        self.assertEqual(created_group.group_uid, 'MS-19-501')
        self.assertEqual(created_group.biz_type, 'steel_plate')
        self.assertEqual(created_group.category_name, '模架')
        self.assertEqual(created_group.match_rule_ids, [31])
        self.assertEqual(created_group.split_status, 'pending_supplier_decision')
        self.assertEqual(created_detail.material_mark, 'P20')
        self.assertEqual(created_detail.match_keyword, '模架')
        self.assertEqual(created_detail.match_rule_id, 31)
        self.assertEqual(created_detail.match_reason, '命中关键字: 模架')

    async def test_create_decision_confirmed_group_syncs_request_detail_supplier(self):
        db = _FakeWorkDb()

        with patch(
            'module_admin.dao.purchase_request_split_group_dao.UnifiedProcurementFlowService.build_group_flow_fields',
            return_value={
                'current_stage_code': 'place_order',
                'stage_snapshot': {'currentStageCode': 'place_order', 'nodes': []},
                'abnormal_flag': False,
                'abnormal_reason': None,
                'abnormal_note': None,
                'frozen_flag': False,
            },
        ):
            await PurchaseRequestSplitGroupDao.create_group(
                db,
                request_id=22,
                group={
                    'group_status': 'decision_confirmed',
                    'supplier_id': 920214,
                    'supplier_name': '青岛鹏信五金制品有限公司',
                    'delivery_date': '2026-06-17',
                    'pricing_mode': 'hardware_price',
                    'final_confirmed_price': 37,
                    'request_nos': ['PR22'],
                    'details': [
                        {
                            'request_detail_id': 601,
                            'remaining_quantity': 2,
                            'receive_mode': 'company_warehouse',
                        }
                    ],
                },
                operator_id=7,
            )

        created_detail = next(obj for obj in db.added if isinstance(obj, PurchaseRequestSplitGroupDetail))
        self.assertEqual(created_detail.snapshot_supplier_id, 920214)
        self.assertEqual(created_detail.snapshot_supplier_name, '青岛鹏信五金制品有限公司')
        update_statement = db.execute.await_args_list[-1].args[0]
        params = update_statement.compile().params
        self.assertEqual(params['supplier_id'], 920214)
        self.assertEqual(params['supplier_name'], '青岛鹏信五金制品有限公司')
        self.assertEqual(params['supplier_confirmed_flag'], 1)
        self.assertEqual(params['updated_by'], 7)

    async def test_replace_request_groups_preserves_group_abnormal_fields(self):
        db = _FakeWorkDb()

        with patch(
            'module_admin.dao.purchase_request_split_group_dao.UnifiedProcurementFlowService.build_group_flow_fields',
            return_value={
                'current_stage_code': 'supplier_decision',
                'stage_snapshot': {'currentStageCode': 'supplier_decision', 'nodes': []},
                'abnormal_flag': True,
                'abnormal_reason': 'supplier_candidate_missing',
                'abnormal_note': 'No supplier candidates available',
                'frozen_flag': False,
            },
        ) as build_flow:
            await PurchaseRequestSplitGroupDao.replace_request_groups(
                db,
                request_id=20,
                groups=[
                    {
                        'group_uid': 'MS-20-501',
                        'biz_type': 'steel_plate',
                        'category_name': '妯℃灦',
                        'split_status': 'pending_supplier_decision',
                        'abnormal_flag': True,
                        'abnormal_reason': 'supplier_candidate_missing',
                        'abnormal_note': 'No supplier candidates available',
                        'supplier_id': None,
                        'supplier_name': None,
                        'mold_id': None,
                        'mold_no': 'M-20',
                        'detail_count': 1,
                        'total_quantity': 2,
                        'total_amount': 0,
                        'request_nos': ['PR20'],
                        'details': [
                            {
                                'request_detail_id': 501,
                                'remaining_quantity': 2,
                                'supplier_id': None,
                                'supplier_name': None,
                                'receive_mode': 'company_warehouse',
                            }
                        ],
                    }
                ],
                operator_id=7,
            )

        created_group = next(obj for obj in db.added if isinstance(obj, PurchaseRequestSplitGroup))
        self.assertTrue(created_group.abnormal_flag)
        self.assertEqual(created_group.abnormal_reason, 'supplier_candidate_missing')
        self.assertEqual(created_group.abnormal_note, 'No supplier candidates available')
        build_kwargs = build_flow.call_args.kwargs
        self.assertTrue(build_kwargs['abnormal_flag'])
        self.assertEqual(build_kwargs['abnormal_reason'], 'supplier_candidate_missing')
        self.assertEqual(build_kwargs['abnormal_note'], 'No supplier candidates available')

    async def test_replace_request_groups_persists_receive_site_snapshot_fields(self):
        db = _FakeWorkDb()

        with patch(
            'module_admin.dao.purchase_request_split_group_dao.UnifiedProcurementFlowService.build_group_flow_fields',
            return_value={
                'current_stage_code': 'supplier_decision',
                'stage_snapshot': {'currentStageCode': 'supplier_decision', 'nodes': []},
                'abnormal_flag': False,
                'abnormal_reason': None,
                'abnormal_note': None,
                'frozen_flag': False,
            },
        ):
            await PurchaseRequestSplitGroupDao.replace_request_groups(
                db,
                request_id=21,
                groups=[
                    {
                        'group_uid': 'MS-21-501',
                        'group_name': '钢料-模架',
                        'receive_mode': 'direct_to_outsource',
                        'receive_site_id': 88,
                        'receive_site_name': '江苏委外点',
                        'receive_site_type': 'outsource',
                        'receive_address_snapshot': '江苏省苏州市昆山市张浦镇',
                        'detail_count': 1,
                        'total_quantity': 2,
                        'total_amount': 0,
                        'request_nos': ['PR21'],
                        'details': [
                            {
                                'request_detail_id': 501,
                                'remaining_quantity': 2,
                                'supplier_id': None,
                                'supplier_name': None,
                                'receive_mode': 'direct_to_outsource',
                            }
                        ],
                    }
                ],
                operator_id=7,
            )

        created_group = next(obj for obj in db.added if isinstance(obj, PurchaseRequestSplitGroup))
        self.assertEqual(created_group.receive_mode, 'direct_to_outsource')
        self.assertEqual(created_group.receive_site_id, 88)
        self.assertEqual(created_group.receive_site_name, '江苏委外点')
        self.assertEqual(created_group.receive_site_type, 'outsource')
        self.assertEqual(created_group.receive_address_snapshot, '江苏省苏州市昆山市张浦镇')

    async def test_mark_group_ordered_persists_follow_up_stage_and_frozen_flag(self):
        db = SimpleNamespace(execute=AsyncMock())

        with patch(
            'module_admin.dao.purchase_request_split_group_dao.UnifiedProcurementFlowService.build_group_flow_fields',
            return_value={
                'current_stage_code': 'follow_up',
                'stage_snapshot': {'currentStageCode': 'follow_up', 'nodes': []},
                'abnormal_flag': False,
                'abnormal_reason': None,
                'abnormal_note': None,
                'frozen_flag': True,
            },
        ):
            await PurchaseRequestSplitGroupDao.mark_group_ordered(
                db,
                group_id=9,
                order_id=101,
                order_no='PO101',
                operator_id=7,
            )

        statement = db.execute.await_args.args[0]
        params = statement.compile().params
        self.assertEqual(params['group_status'], 'ordered')
        self.assertEqual(params['current_stage_code'], 'follow_up')
        self.assertTrue(params['frozen_flag'])


if __name__ == '__main__':
    unittest.main()
