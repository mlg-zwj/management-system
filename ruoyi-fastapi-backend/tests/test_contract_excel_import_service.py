import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pandas as pd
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

from module_admin.entity.do.part_do import Part
from module_admin.service.contract_excel_import_service import ContractExcelImportService


class _FakeScalarResult:
    def __init__(self, first_value=None, all_values=None):
        self._first_value = first_value
        self._all_values = all_values if all_values is not None else ([] if first_value is None else [first_value])

    def first(self):
        return self._first_value

    def all(self):
        return self._all_values


class _FakeExecuteResult:
    def __init__(self, first_value=None, all_values=None):
        self._scalars = _FakeScalarResult(first_value=first_value, all_values=all_values)

    def scalars(self):
        return self._scalars


class ContractExcelImportServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_get_part_no_strategy_prefers_customer_mold_no_when_other_fields_repeat(self):
        mold_df = pd.DataFrame(
            [
                {
                    '零件图号': 'B04111564-002',
                    '物料号': '2408316',
                    '客户模具编号': 'BXBJ2511506A01',
                },
                {
                    '零件图号': 'B04111564-002',
                    '物料号': '2408316',
                    '客户模具编号': 'BXBJ2511506B01',
                },
            ]
        )

        strategy = ContractExcelImportService._get_part_no_strategy(mold_df)

        self.assertEqual(strategy, '客户模具编号')

    async def test_upsert_part_uses_strategy_value_as_part_no(self):
        row = {
            '零件名称': '控制板盒盖（1、拉伸）',
            '零件图号': 'B04111564-002',
            '物料号': '2408316',
            '客户模具编号': 'BXBJ2511506A01',
        }
        mold = SimpleNamespace(id=101, mold_no='BXBJ2511506A01')
        db = SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _FakeExecuteResult(first_value=None),
                    _FakeExecuteResult(first_value=None),
                    _FakeExecuteResult(first_value=None),
                    _FakeExecuteResult(all_values=[]),
                ]
            ),
            flush=AsyncMock(),
            add=MagicMock(),
        )

        part = await ContractExcelImportService._upsert_part(
            db=db,
            row=row,
            mold=mold,
            current_user_id=1,
            row_index=1,
            part_no_strategy='客户模具编号',
        )

        self.assertEqual(part.part_no, 'BXBJ2511506A01')
        self.assertEqual(part.mold_id, 101)
        self.assertEqual(part.mold_no, 'BXBJ2511506A01')
        db.add.assert_called_once()
        db.flush.assert_awaited_once()

    async def test_upsert_part_reuses_single_existing_part_under_same_mold(self):
        row = {
            '零件名称': '控制板盒盖（5、侧翻）',
            '零件图号': 'B04111564-002',
            '物料号': '2408316',
            '客户模具编号': 'BXBJ2511506E01',
        }
        mold = SimpleNamespace(id=105, mold_no='BXBJ2511506E01')
        existing_part = Part(
            part_no='B04111564-002',
            part_name='控制板盒盖（5、侧翻）',
            mold_id=105,
            mold_no='BXBJ2511506E01',
            drawing_no='B04111564-002',
            created_by=1,
        )
        db = SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _FakeExecuteResult(first_value=None),
                    _FakeExecuteResult(first_value=existing_part),
                ]
            ),
            flush=AsyncMock(),
            add=MagicMock(),
        )

        part = await ContractExcelImportService._upsert_part(
            db=db,
            row=row,
            mold=mold,
            current_user_id=1,
            row_index=5,
            part_no_strategy='客户模具编号',
        )

        self.assertIs(part, existing_part)
        self.assertEqual(existing_part.part_no, 'BXBJ2511506E01')
        self.assertEqual(existing_part.mold_id, 105)
        db.add.assert_not_called()
        db.flush.assert_awaited_once()
