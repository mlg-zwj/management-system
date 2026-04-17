import sys
import types
import unittest
from datetime import datetime
from decimal import Decimal
from pathlib import Path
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

from module_admin.entity.vo.process_operation_face_vo import ProcessOperationFaceModel
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.service.process_service import ProcessService


class ProcessServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_update_process_operations_services_syncs_total_hours_to_process(self):
        db = types.SimpleNamespace(commit=AsyncMock())
        operations = [
            ProcessOperationModel(operation_id=1, sequence=1, hours=Decimal('1.70'), reserve_hours=Decimal('1.00')),
            ProcessOperationModel(operation_id=2, sequence=2, hours=Decimal('422.75'), reserve_hours=Decimal('0')),
            ProcessOperationModel(
                operation_id=3,
                sequence=3,
                hours=Decimal('0'),
                faces=[
                    ProcessOperationFaceModel(face_code='A', sequence=1, plan_hours=Decimal('3.86')),
                    ProcessOperationFaceModel(face_code='B', sequence=2, plan_hours=Decimal('1.78')),
                ],
            ),
        ]

        with (
            patch('module_admin.service.process_service.ProcessDao.update_process_operations_dao', AsyncMock()) as update_ops,
            patch('module_admin.service.process_service.ProcessDao.edit_process_dao', AsyncMock()) as edit_process,
        ):
            await ProcessService.update_process_operations_services(db, 920636, operations)

        update_ops.assert_awaited_once_with(db, 920636, operations)
        edit_process.assert_awaited_once()
        _, payload = edit_process.await_args.args
        self.assertEqual(payload['id'], 920636)
        self.assertEqual(payload['total_hours'], Decimal('430.09'))
        self.assertIsInstance(payload['updated_at'], datetime)
        db.commit.assert_awaited_once()
