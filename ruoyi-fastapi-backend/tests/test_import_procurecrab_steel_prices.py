import unittest
from datetime import datetime
from decimal import Decimal

from scripts.import_procurecrab_steel_prices import (
    GL_PRICE_COLUMNS,
    _parse_sql_values_tuple,
    iter_gl_price_rows,
    map_steel_price,
)


class ImportProcurecrabSteelPricesTestCase(unittest.TestCase):
    def test_gl_price_columns_shape_matches_dump(self):
        self.assertEqual(
            GL_PRICE_COLUMNS,
            (
                'id',
                'org_code',
                'item_code',
                'price',
                'item_category',
                'sup_code',
                'sup_name',
                'pricelist_code',
                'pricelist_name',
                'fromdate',
                'todate',
                'created_at',
                'updated_at',
                'status',
                'description',
                'biz_type',
            ),
        )

    def test_parse_single_gl_prices_insert_row(self):
        line = (
            "INSERT INTO \"public\".\"gl_prices\" VALUES "
            "(21, '103', NULL, 5.9, '0-0', '', '', 'PPL2025080012', '', NULL, NULL, "
            "'2026-03-14 15:52:02.632203+08', '2026-04-24 18:00:34.554343+08', 't', '45#', 'GL');"
        )

        rows = list(iter_gl_price_rows([line]))

        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['id'], Decimal('21'))
        self.assertEqual(row['org_code'], '103')
        self.assertIsNone(row['item_code'])
        self.assertEqual(row['price'], Decimal('5.9'))
        self.assertEqual(row['description'], '45#')
        self.assertTrue(row['status'])
        self.assertEqual(row['biz_type'], 'GL')

    def test_map_steel_price_normalizes_gl_price_row(self):
        payload = map_steel_price(
            {
                'id': Decimal('21'),
                'org_code': '103',
                'item_code': None,
                'price': Decimal('5.9'),
                'item_category': '0-0',
                'sup_code': '',
                'sup_name': '',
                'pricelist_code': 'PPL2025080012',
                'pricelist_name': '',
                'fromdate': None,
                'todate': None,
                'created_at': '2026-03-14 15:52:02.632203+08',
                'updated_at': '2026-04-24 18:00:34.554343+08',
                'status': True,
                'description': '45#',
                'biz_type': 'GL',
            },
            operator_id=9,
        )

        self.assertEqual(payload['material_mark'], '45#')
        self.assertEqual(payload['material_name'], '45#')
        self.assertIsNone(payload['specification'])
        self.assertEqual(payload['unit_price'], Decimal('5.9'))
        self.assertEqual(payload['unit'], 'kg')
        self.assertIsNone(payload['supplier_code'])
        self.assertIsNone(payload['supplier_name'])
        self.assertEqual(payload['effective_status'], 'active')
        self.assertEqual(payload['approval_status'], 'approved')
        self.assertEqual(payload['source_type'], 'procurecrab_gl_prices')
        self.assertEqual(payload['source_ref'], '21')
        self.assertEqual(payload['created_by'], 9)
        self.assertEqual(payload['updated_by'], 9)
        self.assertIsInstance(payload['created_at'], datetime)
        self.assertIsInstance(payload['updated_at'], datetime)

    def test_map_steel_price_keeps_real_specification_text(self):
        payload = map_steel_price(
            {
                'id': Decimal('22'),
                'price': Decimal('6.5'),
                'item_category': '50*150*85.8',
                'status': True,
                'description': 'S136',
            },
            operator_id=9,
        )

        self.assertEqual(payload['specification'], '50*150*85.8')

    def test_map_steel_price_drops_long_procurecrab_category_code(self):
        payload = map_steel_price(
            {
                'id': Decimal('25'),
                'price': Decimal('5.9'),
                'item_category': '0-0-0-0-0-0-0-0-0-0-0-0-0-01',
                'status': True,
                'description': '45#',
            },
            operator_id=9,
        )

        self.assertIsNone(payload['specification'])

    def test_parse_sql_values_tuple_keeps_multiline_material_description(self):
        values = _parse_sql_values_tuple(
            "(12, '103', NULL, 17.5000, '0-0', '', NULL, 'PPL', '', '2025-08-01', '9999-12-31', "
            "'2026-03-14 15:51:56.229554+08', '2026-03-14 15:51:56.229554+08', 't', "
            "'CR12MOV硬料\nCR12MOV硬料', 'GL')"
        )

        self.assertEqual(values[14], 'CR12MOV硬料\nCR12MOV硬料')


if __name__ == '__main__':
    unittest.main()
