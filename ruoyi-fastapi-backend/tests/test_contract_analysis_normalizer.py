import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from module_admin.service.contract_analysis_normalizer import ContractAnalysisNormalizer


class ContractAnalysisNormalizerTestCase(unittest.TestCase):
    def test_normalize_new_mold_rows_splits_customer_mold_numbers(self):
        result = {
            '新模开发专项字段': {
                '表格数据': [
                    {
                        '项目编码': 'IMJ6370020008D2512000002-016',
                        '零件名称': '冲压梁',
                        '零件图号': 'N2030000876',
                        '物料号': '20149628',
                        '客户模具编号': 'BXBJ2515175A01/BXBJ2515175B01/BXBJ2515175C01',
                    }
                ]
            }
        }

        normalized = ContractAnalysisNormalizer.normalize_analysis_result(result)
        rows = normalized['新模开发专项字段']['表格数据']

        self.assertEqual(len(rows), 3)
        self.assertEqual(
            [row['客户模具编号'] for row in rows],
            ['BXBJ2515175A01', 'BXBJ2515175B01', 'BXBJ2515175C01'],
        )
        self.assertEqual(rows[0]['零件图号'], 'N2030000876')
        self.assertEqual(len(normalized['新模开发专项字段']['原始表格数据']), 1)

    def test_normalize_new_mold_rows_aligns_project_material_and_mold_numbers(self):
        result = {
            '新模开发专项字段': {
                '表格数据': [
                    {
                        '项目编码': 'PJT-001/PJT-002',
                        '零件名称': '冲压梁',
                        '物料号': 'MAT-001/MAT-002',
                        '客户模具编号': 'MOLD-001/MOLD-002',
                    }
                ]
            }
        }

        normalized = ContractAnalysisNormalizer.normalize_analysis_result(result)
        rows = normalized['新模开发专项字段']['表格数据']

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['项目编码'], 'PJT-001')
        self.assertEqual(rows[0]['物料号'], 'MAT-001')
        self.assertEqual(rows[0]['客户模具编号'], 'MOLD-001')
        self.assertEqual(rows[1]['项目编码'], 'PJT-002')
        self.assertEqual(rows[1]['物料号'], 'MAT-002')
        self.assertEqual(rows[1]['客户模具编号'], 'MOLD-002')

    def test_normalize_preserves_row_when_multi_value_counts_conflict(self):
        result = {
            '新模开发专项字段': {
                '表格数据': [
                    {
                        '项目编码': 'PJT-001/PJT-002',
                        '物料号': 'MAT-001/MAT-002/MAT-003',
                        '客户模具编号': 'MOLD-001/MOLD-002',
                    }
                ]
            }
        }

        normalized = ContractAnalysisNormalizer.normalize_analysis_result(result)
        section = normalized['新模开发专项字段']
        rows = section['表格数据']

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['项目编码'], 'PJT-001/PJT-002')
        self.assertEqual(len(section['归一化告警']), 1)

    def test_normalize_does_not_split_drawing_number(self):
        result = {
            '新模开发专项字段': {
                '表格数据': [
                    {
                        '项目编码': 'PJT-001',
                        '零件图号': 'F41120005/F41120007',
                        '客户模具编号': 'MOLD-001/MOLD-002',
                    }
                ]
            }
        }

        normalized = ContractAnalysisNormalizer.normalize_analysis_result(result)
        rows = normalized['新模开发专项字段']['表格数据']

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['零件图号'], 'F41120005/F41120007')
        self.assertEqual(rows[1]['零件图号'], 'F41120005/F41120007')


if __name__ == '__main__':
    unittest.main()
