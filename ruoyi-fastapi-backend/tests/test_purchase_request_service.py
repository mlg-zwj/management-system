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
    def _normalize_material_category(value):
        return value

    @staticmethod
    def _normalize_procurement_strategy(value):
        return value


purchase_request_detail_service_stub.PurchaseRequestDetailService = _PurchaseRequestDetailService
sys.modules['module_admin.service.purchase_request_detail_service'] = purchase_request_detail_service_stub

from module_admin.entity.vo.purchase_request_vo import DeletePurchaseRequestModel
from module_admin.service.purchase_request_service import PurchaseRequestService


class PurchaseRequestServiceTestCase(unittest.IsolatedAsyncioTestCase):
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

        delete_groups.assert_awaited_once_with(db, [48])
        db.commit.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
