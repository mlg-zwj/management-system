import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from module_admin.service.contract_table_layout_cleaner import ContractTableLayoutCleaner


class ContractTableLayoutCleanerTestCase(unittest.TestCase):
    def test_drop_vertical_label_fragment(self):
        table = [['模'], ['具'], ['名'], ['称']]

        cleaned = ContractTableLayoutCleaner.clean_table(table)

        self.assertEqual(cleaned, [])

    def test_clean_vertical_tech_agreement_table(self):
        table = [
            ['序\n号', '零件\n名称', '图\n号', '零\n件\n材\n料', '成型吨\n位(T)', '模具材料', '模\n具\n穴\n数', '工程数', '产品要求', '样件要\n求'],
            [
                '1',
                '冲压\n后盖\n板\n\\N\n2030\n0012\n60\\定\n尺料\n\\WF\n130L\n\\原色\n\\热镀\n锌钢\n板',
                'N\n2\n0\n3\n0\n0\n0\n1\n2\n6\n0',
                '热\n镀\n锌\n钢\n板',
                '250吨\n冲床\n200吨\n冲床',
                '1、拉伸凸凹模、压料板使用\nToolox33/Cr12MOV；\n2、标准件使用盘起、米思米等品牌；',
                '1*\n1',
                '1、成\n型\n2、落\n冲',
                '1、无扭曲\n变形；',
                '样件需\n求数量\n200件',
            ],
        ]

        cleaned = ContractTableLayoutCleaner.clean_table(table)

        self.assertEqual(cleaned[0], ['序号', '零件名称', '图号', '零件材料', '成型吨位(T)', '模具材料', '模具穴数', '工程数', '产品要求', '样件要求'])
        self.assertEqual(cleaned[1][1], '冲压后盖板')
        self.assertEqual(cleaned[1][2], 'N2030001260')
        self.assertEqual(cleaned[1][3], '热镀锌钢板')
        self.assertEqual(cleaned[1][4], '250吨/冲床/200吨/冲床')
        self.assertEqual(cleaned[1][6], '1*1')
        self.assertIn('Toolox33/Cr12MOV', cleaned[1][5])


if __name__ == '__main__':
    unittest.main()
