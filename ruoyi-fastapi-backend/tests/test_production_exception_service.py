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

from module_admin.entity.vo.production_exception_vo import ProductionExceptionSaveModel
from module_admin.service.production_exception_service import ProductionExceptionService


class ProductionExceptionServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_service_reloads_row_after_commit_before_serializing(self):
        db = SimpleNamespace(commit=AsyncMock())
        inserted_row = SimpleNamespace(id=101)
        latest_row = SimpleNamespace(
            id=101,
            type='machine',
            level='urgent',
            affected_resource='Line A',
            description='Hydraulic fault',
            est_hours=2.5,
            status='open',
            handler=None,
            resolution=None,
            created_at=None,
            closed_at=None,
            source='manual',
            lastmodified=None,
        )
        payload = ProductionExceptionSaveModel(
            type='machine',
            level='urgent',
            affected_resource='Line A',
            description='Hydraulic fault',
            est_hours=2.5,
        )

        with (
            patch(
                'module_admin.service.production_exception_service.ProductionExceptionDao.add_production_exception_dao',
                AsyncMock(return_value=inserted_row),
            ) as add_row,
            patch(
                'module_admin.service.production_exception_service.ProductionExceptionDao.get_production_exception_by_id',
                AsyncMock(return_value=latest_row),
            ) as get_by_id,
        ):
            result = await ProductionExceptionService.add_production_exception_services(db, payload)

        add_row.assert_awaited_once()
        db.commit.assert_awaited_once()
        get_by_id.assert_awaited_once_with(db, 101)
        self.assertEqual(result['id'], 101)
        self.assertEqual(result['type'], 'machine')
        self.assertEqual(result['status'], 'open')
