import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

loguru_stub = types.ModuleType("loguru")
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules["loguru"] = loguru_stub

log_util_stub = types.ModuleType("utils.log_util")
log_util_stub.logger = loguru_stub.logger
sys.modules["utils.log_util"] = log_util_stub

validation_stub = types.ModuleType("pydantic_validation_decorator")

def _identity_decorator(*_args, **_kwargs):
    def _wrapper(target):
        return target
    return _wrapper

validation_stub.NotBlank = _identity_decorator
validation_stub.Size = _identity_decorator
validation_stub.Xss = _identity_decorator
validation_stub.Network = _identity_decorator
validation_stub.__getattr__ = lambda _name: _identity_decorator
sys.modules["pydantic_validation_decorator"] = validation_stub

from module_admin.entity.vo.work_order_vo import WorkOrderCandidateQueryModel
from module_admin.service.work_order_service import WorkOrderService


class WorkOrderCandidateSnapshotServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_candidate_list_uses_snapshot_without_runtime_program_recheck(self):
        candidate_row = {
            "partId": 101,
            "projectNo": "P001",
            "partNo": "PART-01",
            "partName": "零件1",
            "partQuantity": 1,
            "completedQuantity": 0,
            "remainingQuantity": 1,
            "processId": 501,
            "processName": "工艺1",
            "moldId": 201,
            "moldNo": "M001",
            "moldName": "模具1",
            "moldPriority": 1,
            "materialComplete": 1,
            "materialCompleteDate": None,
            "plannedEndTime": None,
            "operationCount": 3,
            "bomVersion": None,
            "bomCount": 0,
            "shortageItemCount": 0,
            "totalShortageQuantity": 0,
            "bomScope": None,
            "bomScopeLabel": None,
            "inTransitQuantity": 0,
            "latestExpectedDate": None,
            "ncProgramStatus": "ready",
            "ncProgramStatusLabel": "齐全",
        }

        with (
            patch("module_admin.service.work_order_service.PartDao.ensure_schema", AsyncMock()),
            patch("module_admin.service.work_order_service.WorkOrderDao.get_work_order_candidates", AsyncMock(return_value=[candidate_row])),
            patch("module_admin.service.work_order_service.BomDao.get_boms_by_part_ids", AsyncMock(return_value=[])),
            patch("module_admin.service.work_order_service.BomDao.get_common_boms_by_mold_ids", AsyncMock(return_value=[])),
            patch("module_admin.service.work_order_service.WorkOrderService._list_material_requirements_for_work_order_context", AsyncMock(return_value=[])),
            patch("module_admin.service.work_order_service.WorkOrderService._build_bom_maps_from_rows", return_value=({}, {})),
            patch("module_admin.service.work_order_service.WorkOrderService._build_requirement_map_from_rows", return_value={} ),
            patch("module_admin.service.work_order_service.WorkOrderService._build_part_mold_map_from_requirement_rows", return_value={}),
            patch("module_admin.service.work_order_service.WorkOrderService._build_part_shared_work_order_group_key_map", return_value={}),
            patch("module_admin.service.work_order_service.WorkOrderService._build_bom_source_pool_map", AsyncMock(return_value={})),
            patch("module_admin.service.work_order_service.WorkOrderService._build_requirement_source_pool_map", AsyncMock(return_value={})),
            patch("module_admin.service.work_order_service.WorkOrderDao.get_open_work_orders_by_part_ids", AsyncMock(return_value=[])),
            patch("module_admin.service.work_order_service.ProcessDao.get_process_operations", AsyncMock(side_effect=AssertionError("should not recheck process operations"))),
        ):
            rows = await WorkOrderService.get_work_order_candidate_list_services(
                db=object(),
                query_object=WorkOrderCandidateQueryModel(),
            )

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].nc_program_status, "ready")


if __name__ == "__main__":
    unittest.main()
