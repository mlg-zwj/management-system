import os
import sys
import unittest
from pathlib import Path


if os.getenv('RUN_RISK_WARNING_INTEGRATION') != '1':
    raise unittest.SkipTest('set RUN_RISK_WARNING_INTEGRATION=1 to run risk warning database integration tests')

os.environ.setdefault('DB_TYPE', 'postgresql')
os.environ.setdefault('DB_HOST', '192.168.3.178')
os.environ.setdefault('DB_PORT', '5432')
os.environ.setdefault('DB_USERNAME', 'postgres')
os.environ.setdefault('DB_PASSWORD', '123')
os.environ.setdefault('DB_DATABASE', 'postgres')

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import text

from config.database import AsyncSessionLocal, async_engine
from module_ai.entity.vo.risk_warning_vo import ObjectAnalyzeRequestModel, RiskTargetModel
from module_ai.service.risk_warning_runtime.risk_warning_service import RiskWarningService


class RiskWarningStage1ServiceTestCase(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def _sql_dir(cls) -> Path:
        return Path(__file__).resolve().parent / 'sql'

    @classmethod
    def _read_statements(cls, filename: str) -> list[str]:
        sql = (cls._sql_dir() / filename).read_text(encoding='utf-8')
        return [item.strip() for item in sql.split(';') if item.strip()]

    async def asyncSetUp(self):
        async with AsyncSessionLocal() as session:
            for statement in self._read_statements('risk_warning_stage1_cleanup.sql'):
                await session.execute(text(statement))
            for statement in self._read_statements('risk_warning_stage1_seed.sql'):
                await session.execute(text(statement))
            await session.commit()

    async def asyncTearDown(self):
        async with AsyncSessionLocal() as session:
            for statement in self._read_statements('risk_warning_stage1_cleanup.sql'):
                await session.execute(text(statement))
            await session.commit()
        await async_engine.dispose()

    async def _analyze_work_order(self, order_no: str):
        async with AsyncSessionLocal() as session:
            return await RiskWarningService.analyze_work_order_risk(
                session,
                RiskTargetModel(type='work_order', no=order_no),
            )

    async def test_production_overdue(self):
        result = await self._analyze_work_order('TW-WO-PROD-002')
        self.assertTrue(result.success)
        self.assertEqual(result.risk.level, 'high')
        self.assertEqual(result.risk.main_blocking_domain, 'production')
        self.assertEqual(result.risk.main_blocking_point, 'overdue_not_completed')
        self.assertIsNone(result.risk.predicted_delay_days)

    async def test_warehouse_not_allocated(self):
        result = await self._analyze_work_order('TW-WO-WH-001')
        self.assertTrue(result.success)
        self.assertEqual(result.risk.level, 'warning')
        self.assertEqual(result.risk.main_blocking_domain, 'warehouse')
        self.assertEqual(result.risk.main_blocking_point, 'not_allocated')

    async def test_warehouse_not_issued(self):
        result = await self._analyze_work_order('TW-WO-WH-003')
        self.assertTrue(result.success)
        self.assertEqual(result.risk.level, 'warning')
        self.assertEqual(result.risk.main_blocking_domain, 'warehouse')
        self.assertEqual(result.risk.main_blocking_point, 'not_issued')

    async def test_exception_repair_open(self):
        result = await self._analyze_work_order('TW-WO-EX-001')
        self.assertTrue(result.success)
        self.assertEqual(result.risk.level, 'high')
        self.assertEqual(result.risk.main_blocking_domain, 'exception')
        self.assertEqual(result.risk.main_blocking_point, 'repair_open')

    async def test_exception_reschedule_pending(self):
        result = await self._analyze_work_order('TW-WO-EX-002')
        self.assertTrue(result.success)
        self.assertEqual(result.risk.level, 'high')
        self.assertEqual(result.risk.main_blocking_domain, 'exception')
        self.assertEqual(result.risk.main_blocking_point, 'reschedule_pending')

    async def test_normal_work_order(self):
        result = await self._analyze_work_order('TW-WO-NORMAL-001')
        self.assertTrue(result.success)
        self.assertEqual(result.risk.level, 'normal')
        self.assertFalse(result.risk.blocking)

    async def test_part_object_aggregation(self):
        async with AsyncSessionLocal() as session:
            result = await RiskWarningService.analyze_object_risk(
                session,
                ObjectAnalyzeRequestModel(type='part', id=-910303),
            )
        self.assertTrue(result.success)
        self.assertEqual(result.risk.level, 'high')
        self.assertEqual(result.risk.main_blocking_domain, 'exception')


if __name__ == '__main__':
    unittest.main()
