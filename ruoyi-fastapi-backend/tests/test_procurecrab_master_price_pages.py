import sys
import types
import unittest
from decimal import Decimal
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from sqlalchemy.orm import DeclarativeBase


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

from module_admin.service.procure_price_service import ProcurePriceAnalysisService
from scripts.import_procurecrab_hardware_prices import iter_wj_price_rows, map_hardware_price
from scripts.import_procurecrab_supplier_rules import map_rule
from scripts.import_procurecrab_suppliers import map_supplier


class ProcureCrabMasterPricePagesSqlTestCase(unittest.TestCase):
    def test_detail_supplier_candidate_endpoints_are_removed(self):
        controller_path = BACKEND_ROOT / 'module_admin' / 'controller' / 'purchase_request_detail_controller.py'
        content = controller_path.read_text(encoding='utf-8')

        self.assertNotIn('supplier-match', content)
        self.assertNotIn('supplier-candidate/list', content)
        self.assertNotIn('supplier-confirm', content)
        self.assertNotIn('PurchaseRequestSupplierMatchService', content)

    def test_migration_creates_master_price_tables_and_menus(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-11_procurecrab_master_price_pages.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS public.procure_steel_price', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS public.procure_hardware_price', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS public.procure_price_approval', content)
        self.assertIn('source_type VARCHAR(50)', content)
        self.assertIn('source_ref VARCHAR(100)', content)
        self.assertIn('currency VARCHAR(16)', content)
        self.assertIn('tax_rate NUMERIC(8, 2)', content)
        self.assertIn('tax_included SMALLINT DEFAULT 1', content)
        self.assertIn("'master/supplier/index'", content)
        self.assertIn("'master/splitRule/index'", content)
        self.assertIn("'master/price/steel/index'", content)
        self.assertIn("'master/price/hardware/index'", content)

    def test_migration_registers_internal_permissions(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-11_procurecrab_master_price_pages.sql'
        content = sql_path.read_text(encoding='utf-8')

        for permission in (
            'master:supplier:list',
            'master:splitRule:list',
            'master:steelPrice:list',
            'master:hardwarePrice:list',
            'master:hardwarePrice:edit',
            'purchase:priceCompare:list',
            'purchase:priceException:list',
        ):
            self.assertIn(permission, content)

    def test_migration_adds_procurecrab_supplier_metadata_to_partner(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-11_procurecrab_master_price_pages.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('ADD COLUMN IF NOT EXISTS category_name VARCHAR(100)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS region_name VARCHAR(100)', content)
        self.assertIn('ADD COLUMN IF NOT EXISTS priority BIGINT DEFAULT 100', content)

    def test_long_fee_migration_creates_rule_table_and_menu(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-16_steel_long_fee.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS public.procure_steel_long_fee_rule', content)
        self.assertIn('length_start NUMERIC(10, 3)', content)
        self.assertIn('length_end NUMERIC(10, 3)', content)
        self.assertIn('fee_price NUMERIC(18, 4)', content)
        self.assertIn("'master/price/steelLongFee/index'", content)
        self.assertIn('master:steelLongFee:list', content)

    def test_steel_price_migration_creates_binding_table_and_unique_index(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-21_procure_steel_price_multi_supplier.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS public.procure_steel_price_supplier', content)
        self.assertIn('CREATE UNIQUE INDEX IF NOT EXISTS uk_procure_steel_price_active_material_price', content)
        self.assertIn('material_mark, unit_price', content)
        self.assertIn('ROW_NUMBER() OVER', content)

    def test_split_rule_supplier_cleanup_migration_drops_unused_supplier_columns(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-22_split_rule_grouping_only.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('DROP COLUMN IF EXISTS supplier_id', content)
        self.assertIn('DROP COLUMN IF EXISTS supplier_name', content)
        self.assertIn('DROP COLUMN IF EXISTS supplier_code', content)


class ProcureCrabSupplierImportTestCase(unittest.TestCase):
    def test_supplier_import_maps_procurecrab_fields_to_partner(self):
        payload = map_supplier(
            {
                'supplier_code': 'S02.0080',
                'name': '闈掑矝绉戝疂鏂版潗鏂欑鎶€鏈夐檺鍏徃',
                'biz_type': ['GANGLIAO'],
                'region': '闈掑矝',
                'area': '灞变笢',
                'contact_person': '闂槑',
                'phone': '15689999181',
                'priority': 8,
                'status': 'active',
                'payment_terms': '鏈堢粨',
                'remarks': 'source',
            },
            operator_id=9,
        )

        self.assertEqual(payload['partner_code'], 'S02.0080')
        self.assertEqual(payload['partner_name'], '闈掑矝绉戝疂鏂版潗鏂欑鎶€鏈夐檺鍏徃')
        self.assertEqual(payload['partner_type'], 2)
        self.assertTrue(payload['category_name'])
        self.assertEqual(payload['region_name'], '闈掑矝')
        self.assertEqual(payload['contact_name'], '闂槑')
        self.assertEqual(payload['contact_phone'], '15689999181')
        self.assertEqual(payload['priority'], 8)
        self.assertEqual(payload['status'], 'active')


class ProcureCrabSplitRulePageTestCase(unittest.TestCase):
    def test_split_rule_page_shows_category_label_match_mode_and_force_split(self):
        page_path = BACKEND_ROOT.parent / 'ruoyi-fastapi-frontend' / 'src' / 'views' / 'master' / 'splitRule' / 'index.vue'
        content = page_path.read_text(encoding='utf-8')

        self.assertIn('materialCategoryLabel(row.materialCategory)', content)
        self.assertIn('matchModeLabel(row.isExact)', content)
        self.assertIn('forceSplitLabel(row.forceSplit)', content)
        self.assertIn('v-model="form.isExact"', content)
        self.assertIn('v-model="form.forceSplit"', content)
        self.assertIn('v-model="form.status"', content)
        self.assertNotIn('v-model="form.supplierCode"', content)
        self.assertNotIn('supplierName', content)
        self.assertNotIn('榛樿渚涘簲鍟咺D', content)
        self.assertNotIn('鍖归厤鑼冨洿', content)
        self.assertNotIn('matchScopeLabel(row.matchScope)', content)

    def test_split_rule_page_is_grouping_only_without_supplier_fields(self):
        page_path = BACKEND_ROOT.parent / 'ruoyi-fastapi-frontend' / 'src' / 'views' / 'master' / 'splitRule' / 'index.vue'
        content = page_path.read_text(encoding='utf-8')

        self.assertNotIn('v-model="form.supplierCode"', content)
        self.assertNotIn('supplierName', content)
        self.assertIn('categoryName', content)
        self.assertIn('materialCategory', content)


class ProcureCrabHardwarePricePageTestCase(unittest.TestCase):
    def test_hardware_price_page_shows_procurecrab_columns(self):
        page_path = BACKEND_ROOT.parent / 'ruoyi-fastapi-frontend' / 'src' / 'views' / 'master' / 'price' / 'hardware' / 'index.vue'
        content = page_path.read_text(encoding='utf-8')

        self.assertIn('currencyLabel(row.currency)', content)
        self.assertIn('taxRateLabel(row.taxRate)', content)
        self.assertIn('taxIncludedLabel(row.taxIncluded)', content)
        self.assertIn('effectiveStatusLabel(row.effectiveStatus)', content)
        self.assertIn('exceptionLabel(row.exceptionLevel, row.exceptionCount)', content)
        self.assertIn('approvalLabel(row.approvalStatus)', content)
        self.assertIn('v-model="form.currency"', content)
        self.assertIn('v-model="form.taxRate"', content)
        self.assertIn('v-model="form.taxIncluded"', content)
        self.assertIn('v-model="form.effectiveStatus"', content)
        self.assertIn('v-model="form.approvalStatus"', content)
        self.assertIn('<el-option label="已驳回" value="rejected" />', content)
        self.assertNotIn('sourceInfoLabel(form)', content)
        self.assertNotIn('鏉ユ簮淇℃伅', content)

    def test_standalone_purchase_price_approval_page_is_not_used(self):
        frontend_root = BACKEND_ROOT.parent / 'ruoyi-fastapi-frontend'

        self.assertFalse((frontend_root / 'src' / 'views' / 'purchase' / 'priceApproval' / 'index.vue').exists())
        self.assertFalse((frontend_root / 'src' / 'api' / 'purchase' / 'priceApproval.js').exists())

    def test_steel_long_fee_page_contains_range_and_fee_fields(self):
        page_path = BACKEND_ROOT.parent / 'ruoyi-fastapi-frontend' / 'src' / 'views' / 'master' / 'price' / 'steelLongFee' / 'index.vue'
        content = page_path.read_text(encoding='utf-8')

        self.assertIn('v-model="form.materialMark"', content)
        self.assertIn('materialMarkOptions', content)
        self.assertIn('v-model="form.supplierId"', content)
        self.assertIn('v-model="form.lengthStart"', content)
        self.assertIn('v-model="form.lengthEnd"', content)
        self.assertIn('v-model="form.feePrice"', content)
        self.assertIn('listProcureSupplier', content)
        self.assertIn('listDesignDensity', content)
        self.assertNotIn('allow-create', content)


class ProcureCrabSplitRuleImportTestCase(unittest.TestCase):
    def test_rule_import_maps_grouping_only_without_supplier_binding(self):
        payload = map_rule(
            {
                'id': 91,
                'supplier_code': 'S04.0416',
                'biz_type': 'GANGLIAO',
                'priority': 0,
                'is_exact': False,
                'is_enabled': True,
                'start_date': None,
                'end_date': None,
                'remark': 'legacy',
                'category_name': '闆朵欢',
                'keywords': '绗斿潡,鎶樺集鍧?',
                'force_split': True,
            },
            {'id': 920213, 'partner_code': 'S04.0416', 'partner_name': 'supplier-name'},
        )

        self.assertNotIn('supplier_code', payload)
        self.assertNotIn('supplier_id', payload)
        self.assertNotIn('supplier_name', payload)
        self.assertEqual(payload['material_category'], 'steel_plate')
        self.assertEqual(payload['category_name'], '闆朵欢')
        self.assertEqual(payload['keyword_text'], '绗斿潡,鎶樺集鍧?')
        self.assertEqual(payload['is_exact'], 0)
        self.assertEqual(payload['force_split'], 1)
        self.assertEqual(payload['status'], 'active')


class ProcureCrabHardwarePriceImportTestCase(unittest.TestCase):
    def test_hardware_price_import_maps_wj_prices_dump_row(self):
        sql = (
            'INSERT INTO "public"."wj_prices" VALUES '
            "(124, '103', 'SWH50-80', 23.5700, NULL, 'S03.0078', "
            "'闈掑矝绉戣揪妯″叿鏉愭枡閰嶄欢鏈夐檺鍏徃', 'PPL2024030009', '绉戣揪', "
            "'2026-01-07', '9999-12-31', "
            "'2026-03-21 09:09:46.043017+08', '2026-03-21 09:09:46.043017+08', "
            "'t', NULL, 'WJ', NULL, '', '', '', 'PCS', 'CNY', 13.00, 't', "
            "'approved', NULL, '', NULL, 'legacy', '', '', '', '');"
        )

        rows = list(iter_wj_price_rows([sql]))
        payload = map_hardware_price(rows[0], operator_id=9)

        self.assertEqual(payload['source_type'], 'procurecrab_wj_prices')
        self.assertEqual(payload['source_ref'], '124')
        self.assertEqual(payload['material_no'], 'SWH50-80')
        self.assertEqual(payload['material_name'], 'SWH50-80')
        self.assertEqual(payload['unit_price'], Decimal('23.5700'))
        self.assertEqual(payload['unit'], 'PCS')
        self.assertEqual(payload['currency'], 'CNY')
        self.assertEqual(payload['tax_rate'], Decimal('13.00'))
        self.assertEqual(payload['tax_included'], 1)
        self.assertIsNone(payload['remark'])
        self.assertEqual(payload['supplier_code'], 'S03.0078')
        self.assertEqual(payload['supplier_name'], '闈掑矝绉戣揪妯″叿鏉愭枡閰嶄欢鏈夐檺鍏徃')
        self.assertEqual(payload['effective_status'], 'active')
        self.assertEqual(payload['approval_status'], 'approved')
        self.assertEqual(payload['created_by'], 9)
        self.assertEqual(payload['updated_by'], 9)

    def test_hardware_price_import_keeps_real_description_in_remark_only(self):
        sql = (
            'INSERT INTO "public"."wj_prices" VALUES '
            "(201, '103', 'TEST-01', 1.2300, NULL, 'S03.0078', "
            "'闈掑矝绉戣揪妯″叿鏉愭枡閰嶄欢鏈夐檺鍏徃', 'PPL2024030009', '绉戣揪', "
            "'2026-01-07', '9999-12-31', "
            "'2026-03-21 09:09:46.043017+08', '2026-03-21 09:09:46.043017+08', "
            "'t', '鎵嬪伐琛ュ厖璇存槑', 'WJ', NULL, '', '', '', 'PCS', 'CNY', 13.00, 't', "
            "'approved', NULL, '', NULL, 'legacy', '', '', '', '');"
        )

        rows = list(iter_wj_price_rows([sql]))
        payload = map_hardware_price(rows[0], operator_id=9)

        self.assertEqual(payload['remark'], '鎵嬪伐琛ュ厖璇存槑')


class ProcureCrabPriceAnalysisServiceTestCase(unittest.TestCase):
    def test_hardware_price_rows_flag_duplicate_active_supplier_prices(self):
        rows = ProcurePriceAnalysisService.build_hardware_price_rows(
            [
                {
                    'id': 1,
                    'materialNo': 'CB10-35',
                    'materialName': 'CB10-35',
                    'supplierId': 8,
                    'supplierName': 'A',
                    'unitPrice': Decimal('0.4000'),
                    'currency': 'CNY',
                    'taxRate': Decimal('13.00'),
                    'taxIncluded': 1,
                    'effectiveStatus': 'active',
                    'approvalStatus': 'approved',
                    'sourceType': 'procurecrab_wj_prices',
                    'sourceRef': 'wj-1',
                },
                {
                    'id': 2,
                    'materialNo': 'CB10-35',
                    'materialName': 'CB10-35',
                    'supplierId': 8,
                    'supplierName': 'A',
                    'unitPrice': Decimal('0.4100'),
                    'currency': 'CNY',
                    'taxRate': Decimal('13.00'),
                    'taxIncluded': 1,
                    'effectiveStatus': 'active',
                    'approvalStatus': 'approved',
                },
                {
                    'id': 3,
                    'materialNo': 'CB10-35',
                    'materialName': 'CB10-35',
                    'supplierId': 9,
                    'supplierName': 'B',
                    'unitPrice': Decimal('0.3140'),
                    'currency': 'CNY',
                    'taxRate': Decimal('13.00'),
                    'taxIncluded': 1,
                    'effectiveStatus': 'active',
                    'approvalStatus': 'approved',
                    'sourceType': 'split_group_quote',
                    'sourceRef': 'split_group:41:detail:7101',
                },
            ]
        )

        rows_by_id = {row.id: row for row in rows}
        self.assertEqual(rows_by_id[1].exception_level, 'high')
        self.assertEqual(rows_by_id[1].exception_count, 1)
        self.assertEqual(rows_by_id[2].exception_level, 'high')
        self.assertEqual(rows_by_id[2].exception_count, 1)
        self.assertEqual(rows_by_id[3].exception_level, 'normal')
        self.assertEqual(rows_by_id[3].exception_count, 0)
        self.assertEqual(rows_by_id[1].source_type, 'procurecrab_wj_prices')
        self.assertEqual(rows_by_id[1].source_type_label, '基础库价')
        self.assertEqual(rows_by_id[3].source_type, 'split_group_quote')
        self.assertEqual(rows_by_id[3].source_ref, 'split_group:41:detail:7101')
        self.assertTrue(rows_by_id[3].source_type_label)

    def test_price_compare_rows_rank_suppliers_and_pick_lowest_price(self):
        rows = ProcurePriceAnalysisService.build_price_compare_rows(
            [
                {
                    'materialNo': 'M-001',
                    'materialName': 'Guide pin',
                    'supplierId': 11,
                    'supplierName': 'Beta',
                    'unitPrice': Decimal('12.50'),
                    'sourceType': 'hardware',
                },
                {
                    'materialNo': 'M-001',
                    'materialName': 'Guide pin',
                    'supplierId': 10,
                    'supplierName': 'Alpha',
                    'unitPrice': Decimal('10.00'),
                    'sourceType': 'hardware',
                    'quoteStatus': 'quoted',
                    'supplierDeliveryDate': '2026-07-01',
                    'quoteRemark': 'fast delivery',
                    'negotiatedPrice': Decimal('9.50'),
                },
                {
                    'materialNo': 'M-001',
                    'materialName': 'Guide pin',
                    'supplierId': 12,
                    'supplierName': 'Gamma',
                    'unitPrice': Decimal('16.00'),
                    'sourceType': 'hardware',
                },
            ]
        )

        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row.material_no, 'M-001')
        self.assertEqual(row.supplier_count, 3)
        self.assertEqual(row.recommended_supplier_name, 'Alpha')
        self.assertEqual(row.lowest_price, Decimal('10.00'))
        self.assertEqual(row.second_lowest_price, Decimal('12.50'))
        self.assertEqual(row.price_spread, Decimal('6.00'))
        self.assertEqual(row.risk_level, 'warning')
        self.assertEqual(row.quotes[0]['quoteStatus'], 'quoted')
        self.assertEqual(row.quotes[0]['supplierDeliveryDate'], '2026-07-01')
        self.assertEqual(row.quotes[0]['quoteRemark'], 'fast delivery')
        self.assertEqual(row.quotes[0]['negotiatedPrice'], Decimal('9.50'))

    def test_price_exception_rows_include_duplicate_active_and_large_spread(self):
        rows = ProcurePriceAnalysisService.build_price_exception_rows(
            [
                {
                    'materialNo': 'S45C',
                    'materialName': 'S45C',
                    'supplierId': 20,
                    'supplierName': 'Steel A',
                    'unitPrice': Decimal('8.00'),
                    'sourceType': 'steel',
                },
                {
                    'materialNo': 'S45C',
                    'materialName': 'S45C',
                    'supplierId': 20,
                    'supplierName': 'Steel A',
                    'unitPrice': Decimal('8.50'),
                    'sourceType': 'steel',
                },
                {
                    'materialNo': 'S45C',
                    'materialName': 'S45C',
                    'supplierId': 21,
                    'supplierName': 'Steel B',
                    'unitPrice': Decimal('20.00'),
                    'sourceType': 'steel',
                },
            ]
        )

        exception_types = {row.exception_type for row in rows}
        self.assertIn('duplicate_active_price', exception_types)
        self.assertIn('large_price_spread', exception_types)


if __name__ == '__main__':
    unittest.main()
