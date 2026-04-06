import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from module_admin.service.contract_table_candidate_service import ContractTableCandidateService


class ContractTableCandidateServiceTestCase(unittest.TestCase):
    def test_repair_structured_info_adds_missing_tech_table_row(self):
        structured_info = {
            '新模开发专项字段': {
                '表格数据': [
                    {
                        '序号': 1,
                        '项目编码': 'IMJ6370020008D2512000002-016',
                        '产品型号': '美式27寸洗衣机项目',
                        '零件名称': '冲压梁',
                        '零件图号': 'N2030000876',
                        '物料号': '20149628',
                        '客户模具编号': 'BXBJ2515175A01/BXBJ2515175B01',
                    }
                ]
            }
        }
        pdf_data = {
            'tables': [
                {
                    'data': [
                        ['序\n号', '零件\n名称', '图\n号', '零\n件\n材\n料', '成型吨\n位(T)', '模具寿命(\n万次)', '模具材料', '模\n具\n穴\n数', '工程数', '产品要求', '样件要\n求'],
                        [
                            '1',
                            '冲压\n后盖\n板\n\\N\n2030\n0012\n60\\定\n尺料\n\\WF\n130L\n\\原色\n\\热镀\n锌钢\n板',
                            'N\n2\n0\n3\n0\n0\n0\n1\n2\n6\n0',
                            '热\n镀\n锌\n钢\n板',
                            '250吨\n冲床\n200吨\n冲床',
                            '50',
                            '1、拉伸凸凹模',
                            '1*\n1',
                            '1、成\n型',
                            '1、无扭曲',
                            '样件需\n求数量\n200件',
                        ],
                    ]
                }
            ]
        }
        contract_type = {'business': '新模开发'}

        repaired = ContractTableCandidateService.repair_structured_info(structured_info, pdf_data, contract_type)
        rows = repaired['新模开发专项字段']['表格数据']

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]['零件名称'], '冲压后盖板')
        self.assertEqual(rows[1]['零件图号'], 'N2030001260')
        self.assertEqual(rows[1]['型腔数'], '1*1')
        self.assertIn('拉伸凸凹模', rows[1]['模具材料'])


if __name__ == '__main__':
    unittest.main()
