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

message_center_service_stub = types.ModuleType('module_admin.service.message_center_service')


class _MessageCenterService:
    @staticmethod
    async def create_business_trace(*args, **kwargs):
        return None

    @staticmethod
    async def create_targeted_business_notice(*args, **kwargs):
        return None


message_center_service_stub.MessageCenterService = _MessageCenterService
sys.modules['module_admin.service.message_center_service'] = message_center_service_stub

purchase_request_detail_service_stub = types.ModuleType('module_admin.service.purchase_request_detail_service')


class _PurchaseRequestDetailService:
    @staticmethod
    async def assert_no_related_order_details(*args, **kwargs):
        return None

    @staticmethod
    async def cleanup_stage4_artifacts_for_details(*args, **kwargs):
        return None

    @staticmethod
    async def _sync_bom_purchase_state(*args, **kwargs):
        return None

    @staticmethod
    async def sync_tracking_for_request_details(*args, **kwargs):
        return None

    @staticmethod
    def _normalize_material_category(value):
        return value

    @staticmethod
    def _normalize_procurement_strategy(value):
        return value


purchase_request_detail_service_stub.PurchaseRequestDetailService = _PurchaseRequestDetailService
sys.modules['module_admin.service.purchase_request_detail_service'] = purchase_request_detail_service_stub

from module_admin.entity.vo.purchase_request_vo import DeletePurchaseRequestModel
from module_admin.service.purchase_request_execution_snapshot_service import PurchaseRequestExecutionSnapshotService
from module_admin.service.purchase_request_read_model_service import PurchaseRequestReadModelService
from module_admin.service.purchase_request_service import PurchaseRequestService


class PurchaseRequestServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_purchase_request_read_side_is_owned_by_split_services(self):
        service_source = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_request_service.py'
        ).read_text(encoding='utf-8')
        snapshot_source = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_request_execution_snapshot_service.py'
        ).read_text(encoding='utf-8')
        read_model_source = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'purchase_request_read_model_service.py'
        ).read_text(encoding='utf-8')

        for marker in [
            'class PurchaseRequestExecutionSnapshotService:',
            'def load_request_execution_snapshot_map',
            'func.count(PurchaseRequestSplitGroup.id)',
            'PurchaseSupplierDelivery.arrival_status.in_',
            'PurchaseOrderDetail.inbound_quantity',
        ]:
            self.assertIn(marker, snapshot_source)
            self.assertNotIn(marker, service_source)

        for marker in [
            'class PurchaseRequestReadModelService:',
            'def build_request_summary',
            'def build_request_progress_fields',
            'def enrich_purchase_request_rows',
            'DesignOrderService._build_stage_progress_payload',
            'PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_ids',
        ]:
            self.assertIn(marker, read_model_source)
            self.assertNotIn(marker, service_source)

        for marker in [
            'PurchaseRequestExecutionSnapshotService.load_request_execution_snapshot_map',
            'PurchaseRequestReadModelService.get_purchase_request_list_services',
            'PurchaseRequestReadModelService.enrich_purchase_request_rows',
        ]:
            self.assertIn(marker, service_source)

    async def test_purchase_request_facade_delegates_read_model_services(self):
        query_object = SimpleNamespace(keyword='PR202606')
        with patch.object(
            PurchaseRequestReadModelService,
            'get_purchase_request_list_services',
            AsyncMock(return_value=['row']),
        ) as read_list:
            result = await PurchaseRequestService.get_purchase_request_list_services(
                SimpleNamespace(),
                query_object,
                is_page=True,
            )

        self.assertEqual(result, ['row'])
        read_list.assert_awaited_once()
        self.assertIs(read_list.await_args.args[1], query_object)
        self.assertTrue(read_list.await_args.args[2])
        self.assertIs(read_list.await_args.kwargs['snapshot_service'], PurchaseRequestService)

    async def test_purchase_request_facade_delegates_execution_snapshot_service(self):
        with patch.object(
            PurchaseRequestExecutionSnapshotService,
            'load_request_execution_snapshot_map',
            AsyncMock(return_value={18: {'purchase_order_count': 1}}),
        ) as load_snapshot:
            result = await PurchaseRequestService._load_request_execution_snapshot_map(SimpleNamespace(), [18])

        self.assertEqual(result, {18: {'purchase_order_count': 1}})
        load_snapshot.assert_awaited_once()
        self.assertEqual(load_snapshot.await_args.args[1], [18])

    async def test_add_purchase_request_starts_workflow_and_sets_pending_approval_fields(self):
        db = SimpleNamespace(commit=AsyncMock())
        purchase_request = SimpleNamespace(
            request_no='PR202605080001',
            status=0,
            applicant_name='张三',
            created_by=12,
            applicant_id=12,
            title='测试采购申请',
            id=3001,
        )
        request_model = SimpleNamespace(
            request_no=None,
            status=None,
            applicant_name='张三',
            created_by=12,
            applicant_id=12,
            title='测试采购申请',
        )

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestService.generate_request_no',
                AsyncMock(return_value='PR202605080001'),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.add_purchase_request_dao',
                AsyncMock(return_value=purchase_request),
            ),
            patch(
                'module_admin.service.purchase_request_service.WorkflowService.start_process_services',
                AsyncMock(return_value=SimpleNamespace(id=9001)),
            ) as start_process,
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ) as edit_request,
            patch(
                'module_admin.service.purchase_request_service.MessageCenterService.create_business_trace',
                AsyncMock(),
            ),
        ):
            result = await PurchaseRequestService.add_purchase_request_services(db, request_model)

        self.assertEqual(result, 3001)
        start_process.assert_awaited_once()
        edit_request.assert_awaited_once()
        self.assertEqual(request_model.status, 0)

    async def test_enrich_purchase_request_rows_adds_unified_stage_fields(self):
        rows = [
            {
                'id': 18,
                'status': 1,
                'request_no': 'PR202605080018',
            }
        ]
        detail = SimpleNamespace(
            request_id=18,
            supplier_confirmed_flag=1,
            supplier_name='S02.0080',
            material_category='hardware_standard',
            procurement_strategy='hardware_standard',
        )

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_ids',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestService._load_request_execution_snapshot_map',
                AsyncMock(
                    return_value={
                        18: {
                            'split_group_count': 1,
                            'purchase_order_count': 1,
                            'accepted_order_count': 1,
                            'delivery_count': 0,
                            'arrival_count': 0,
                            'inbound_count': 0,
                            'ordered_quantity': 0,
                            'inbound_quantity': 0,
                        }
                    }
                ),
            ),
        ):
            enriched = await PurchaseRequestService._enrich_purchase_request_rows(SimpleNamespace(), rows)

        self.assertEqual(enriched[0]['decisionStatus'], 'confirmed')
        self.assertEqual(enriched[0]['assignedDetailCount'], 1)
        self.assertEqual(enriched[0]['currentStageCode'], 'follow_up')
        self.assertEqual(enriched[0]['currentStageLabel'], '跟单催货')
        self.assertEqual(enriched[0]['currentStatusLabel'], '跟单中')

    async def test_enrich_purchase_request_rows_prefers_persisted_unified_fields(self):
        rows = [
            {
                'id': 18,
                'status': 1,
                'approval_status': 'approved',
                'current_stage_code': 'split_group',
                'stage_snapshot': {
                    'currentStageCode': 'split_group',
                    'nodes': [
                        {'code': 'upload_import', 'label': '上传导入', 'completed': True, 'status': 'completed'},
                        {'code': 'approval_confirm', 'label': '审批确认', 'completed': True, 'status': 'completed'},
                        {'code': 'split_group', 'label': '拆单分组', 'completed': False, 'status': 'current'},
                    ],
                },
                'abnormal_flag': False,
                'abnormal_reason': None,
            }
        ]

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_ids',
                AsyncMock(
                    return_value=[
                        SimpleNamespace(
                            request_id=18,
                            supplier_confirmed_flag=1,
                            supplier_name='S02.0080',
                            material_category='hardware_standard',
                            procurement_strategy='hardware_standard',
                        )
                    ]
                ),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestService._load_request_execution_snapshot_map',
                AsyncMock(
                    return_value={
                        18: {
                            'split_group_count': 1,
                            'purchase_order_count': 1,
                            'accepted_order_count': 1,
                            'delivery_count': 0,
                            'arrival_count': 0,
                            'inbound_count': 0,
                            'ordered_quantity': 0,
                            'inbound_quantity': 0,
                        }
                    }
                ),
            ),
        ):
            enriched = await PurchaseRequestService._enrich_purchase_request_rows(SimpleNamespace(), rows)

        self.assertEqual(enriched[0]['currentStageCode'], 'split_group')
        self.assertEqual(enriched[0]['currentStageLabel'], '拆单分组')

    async def test_refresh_purchase_request_flow_fields_overwrites_stale_snapshot(self):
        purchase_request = SimpleNamespace(id=78, status=2, approval_status='approved')
        stale_snapshot = {
            'currentStageCode': 'split_group',
            'nodes': [
                {'code': 'split_group', 'label': '拆单分组', 'completed': False, 'status': 'current'},
            ],
        }

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=purchase_request),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestService._load_request_execution_snapshot_map',
                AsyncMock(
                    return_value={
                        78: {
                            'split_group_count': 2,
                            'purchase_order_count': 2,
                            'accepted_order_count': 2,
                            'delivery_count': 5,
                            'arrival_count': 5,
                            'inbound_count': 6,
                            'ordered_quantity': 73,
                            'inbound_quantity': 51,
                        }
                    }
                ),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ) as edit_request,
        ):
            result = await PurchaseRequestService.refresh_purchase_request_flow_fields(
                SimpleNamespace(), 78, stage_snapshot=stale_snapshot
            )

        self.assertEqual(result['current_stage_code'], 'finish_inbound')
        edit_request.assert_awaited_once()
        update_payload = edit_request.await_args.args[1]
        self.assertEqual(update_payload['id'], 78)
        self.assertEqual(update_payload['current_stage_code'], 'finish_inbound')
        finish_node = next(node for node in update_payload['stage_snapshot']['nodes'] if node['code'] == 'finish_inbound')
        self.assertEqual(finish_node['status'], 'current')
        self.assertFalse(finish_node['completed'])

    async def test_delete_purchase_request_cleans_split_groups(self):
        db = SimpleNamespace(commit=AsyncMock())
        purchase_request = SimpleNamespace(id=48, status=0)
        detail = SimpleNamespace(id=501, bom_id=701)

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=purchase_request),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id',
                AsyncMock(return_value=[detail]),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDetailService.assert_no_related_order_details',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestService._release_active_scrap_decisions_for_details',
                AsyncMock(),
            ) as release_scrap,
            patch(
                'module_admin.service.purchase_request_service.WorkflowService.cancel_business_processes_services',
                AsyncMock(),
            ) as cancel_workflows,
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDetailService.cleanup_stage4_artifacts_for_details',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDetailDao.delete_purchase_request_detail_dao',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.delete_purchase_request_dao',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestSplitGroupDao.delete_groups_by_request_ids',
                AsyncMock(),
            ) as delete_groups,
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDetailService._sync_bom_purchase_state',
                AsyncMock(),
            ),
        ):
            await PurchaseRequestService.delete_purchase_request_services(
                db,
                DeletePurchaseRequestModel(ids='48'),
            )

        release_scrap.assert_awaited_once_with(db, [501])
        cancel_workflows.assert_awaited_once_with(db, 'purchase_request', [48])
        delete_groups.assert_awaited_once_with(db, [48])
        db.commit.assert_awaited_once()

    async def test_delete_purchase_request_releases_active_scrap_decisions_before_delete(self):
        decision = SimpleNamespace(id=9, request_detail_id=502)

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids',
                AsyncMock(return_value=[decision]),
            ) as get_decisions,
            patch(
                'module_admin.service.purchase_request_service.DesignOrderService._release_scrap_decision',
                AsyncMock(),
            ) as release_decision,
        ):
            await PurchaseRequestService._release_active_scrap_decisions_for_details(
                SimpleNamespace(),
                [502],
            )

        get_decisions.assert_awaited_once()
        release_decision.assert_awaited_once()
        self.assertEqual(release_decision.await_args.kwargs['release_reason'], '采购申请删除释放闲置料占用')

    async def test_delete_design_upload_purchase_request_is_blocked(self):
        db = SimpleNamespace(commit=AsyncMock())
        purchase_request = SimpleNamespace(id=49, status=0, source_system='design_upload')

        with patch(
            'module_admin.service.purchase_request_service.PurchaseRequestDao.get_purchase_request_by_id',
            AsyncMock(return_value=purchase_request),
        ):
            with self.assertRaisesRegex(ValueError, '设计上传单不能在采购申请中删除'):
                await PurchaseRequestService.delete_purchase_request_services(
                    db,
                    DeletePurchaseRequestModel(ids='49'),
                )

        db.commit.assert_not_awaited()

    async def test_cancel_design_upload_purchase_request_is_blocked(self):
        db = SimpleNamespace(commit=AsyncMock())
        purchase_request = SimpleNamespace(id=50, status=0, source_system='design_upload')

        with patch(
            'module_admin.service.purchase_request_service.PurchaseRequestDao.get_purchase_request_by_id',
            AsyncMock(return_value=purchase_request),
        ):
            with self.assertRaisesRegex(ValueError, '设计上传单不能在采购申请中取消'):
                await PurchaseRequestService.cancel_purchase_request_services(db, 50, 'admin')

        db.commit.assert_not_awaited()

    async def test_resubmit_rejected_purchase_request_creates_new_workflow_instance(self):
        db = SimpleNamespace(commit=AsyncMock())
        request = SimpleNamespace(
            id=21,
            request_no='PR202605080021',
            approval_status='rejected',
            applicant_id=12,
            applicant_name='张三',
            title='重提测试',
            status=0,
        )

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=request),
            ),
            patch(
                'module_admin.service.purchase_request_service.WorkflowService.start_process_services',
                AsyncMock(return_value=SimpleNamespace(id=9010)),
            ) as start_process,
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ) as edit_request,
        ):
            await PurchaseRequestService.resubmit_purchase_request_approval_services(db, 21)

        start_process.assert_awaited_once()
        update_dict = edit_request.await_args.args[1]
        self.assertEqual(update_dict['workflow_instance_id'], 9010)
        self.assertEqual(update_dict['approval_status'], 'pending')

    async def test_direct_approve_purchase_request_service_is_blocked_in_phase2(self):
        with self.assertRaisesRegex(ValueError, '采购审批中心'):
            await PurchaseRequestService.approve_purchase_request_services(
                SimpleNamespace(),
                purchase_request_id=18,
                approval_id=7,
                approval_name='审批人',
            )


if __name__ == '__main__':
    unittest.main()
