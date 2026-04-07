import sys
import types
import unittest
import json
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
    def test_expand_mold_rows_splits_combined_customer_mold_no(self):
        mold_rows = [
            {
                '项目编码': 'IMJ6370020008D2512000002-016',
                '零件名称': '冲压梁',
                '客户模具编号': 'BXBJ2515175A01/BXBJ2515175B01/BXBJ2515175C01',
            }
        ]

        expanded = ContractExcelImportService._expand_mold_rows(mold_rows)

        self.assertEqual(len(expanded), 3)
        self.assertEqual(
            [row['客户模具编号'] for row in expanded],
            ['BXBJ2515175A01', 'BXBJ2515175B01', 'BXBJ2515175C01'],
        )

    def test_build_mold_no_generates_stable_fallback_when_customer_mold_no_missing(self):
        row = {
            '序号': '1',
            '零件图号': 'N2030001260',
            '物料号': '2030001260',
            '零件名称': '冲压后盖板',
            '客户模具编号': '未找到',
        }
        project = SimpleNamespace(project_no='IMJ6370020008D2512000002-016')

        mold_no = ContractExcelImportService._build_mold_no(row=row, project=project, row_index=2)
        mold_no_second = ContractExcelImportService._build_mold_no(row=row, project=project, row_index=2)

        self.assertEqual(mold_no, mold_no_second)
        self.assertTrue(mold_no.startswith('AUTO-IMJ6370020008D2512000002-016-1-'))
        self.assertLessEqual(len(mold_no), 50)

    def test_build_part_no_skips_placeholder_customer_mold_no(self):
        row = {
            '零件名称': '冲压后盖板',
            '零件图号': 'N2030001260',
            '物料号': '2030001260',
            '客户模具编号': '未找到',
        }
        mold = SimpleNamespace(id=201, mold_no='AUTO-IMJ6370020008D2512000002-016-1-N20300-df05a5c0')

        part_no = ContractExcelImportService._build_part_no(
            row=row,
            mold=mold,
            row_index=2,
            part_no_strategy='客户模具编号',
        )

        self.assertEqual(part_no, '2030001260')

    def test_extract_mold_material_moves_long_requirement_text_to_description(self):
        description_payload = {}
        row = {
            '模具材料': '1、拉伸凸凹模、压料板使用Toolox33/Cr12MOV；\n2、标准件使用盘起、米思米等品牌；\n3、垫板需要热处理不低于HRC42°；'
        }

        material = ContractExcelImportService._extract_mold_material(row=row, description_payload=description_payload)

        self.assertIsNone(material)
        self.assertIn('模具材料原文', description_payload)

    def test_parse_cavity_num_supports_matrix_value(self):
        self.assertEqual(ContractExcelImportService._parse_cavity_num('1*1'), 1)
        self.assertEqual(ContractExcelImportService._parse_cavity_num('2×3'), 6)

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

    async def test_upsert_mold_preserves_long_material_in_description_only(self):
        row = {
            '项目编码': 'IMJ6370020008D2512000002-016',
            '产品型号': '美式27寸洗衣机项目',
            '客户模具编号': 'BXBJ2515175A01',
            '零件名称': '冲压梁',
            '零件图号': 'N2030000876',
            '型腔数': '1*1',
            '模具材料': '1、拉伸凸凹模、压料板使用Toolox33/Cr12MOV；\n2、标准件使用盘起、米思米等品牌；\n3、垫板需要热处理不低于HRC42°；',
            '设备吨位': '250吨冲床/200吨冲床',
            '模具寿命': '50万次',
            '免费样件数量': '200',
            '单价': '',
        }
        project = SimpleNamespace(id=920994, project_no='IMJ6370020008D2512000002-016')
        db = SimpleNamespace(
            execute=AsyncMock(side_effect=[_FakeExecuteResult(first_value=None)]),
            flush=AsyncMock(),
            add=MagicMock(),
        )

        mold = await ContractExcelImportService._upsert_mold(
            db=db,
            row=row,
            project=project,
            current_user_id=1,
            row_index=1,
        )

        self.assertIsNone(mold.material)
        self.assertEqual(mold.cavity_num, 1)
        description = json.loads(mold.description)
        self.assertIn('模具材料原文', description)
        db.add.assert_called_once()
        db.flush.assert_awaited_once()
