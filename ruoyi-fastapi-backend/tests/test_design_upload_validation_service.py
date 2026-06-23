import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from module_admin.service.design_upload_validation_service import DesignUploadValidationService


class DesignUploadValidationServiceTestCase(unittest.TestCase):
    def test_validation_reads_unified_snake_case_fields(self):
        rows = [
            {
                "rowIndex": 1,
                "item_code_full": "GP-20-120",
                "item_name": "GuidePin",
                "spec_raw": "20x120",
                "qty": 2,
                "unit": "pcs",
                "brand": "MISUMI",
            }
        ]

        result = DesignUploadValidationService.validate_preview_rows(rows, "M250230-P1", "hardware")

        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["riskItems"], [])
        self.assertTrue(result["canImport"])

    def test_validation_accepts_common_hardware_item_codes(self):
        for item_code in ["GP-20-120", "HW-035", "S03.0078", "R-BZ-001", "LP-02"]:
            with self.subTest(item_code=item_code):
                rows = [
                    {
                        "rowIndex": 1,
                        "item_code_full": item_code,
                        "item_name": "GuidePin",
                        "spec_raw": "20x120",
                        "qty": 2,
                        "brand": "MISUMI",
                    }
                ]

                result = DesignUploadValidationService.validate_preview_rows(rows, "M250230-P1", "hardware")

                self.assertEqual(result["errors"], [])
                self.assertTrue(result["canImport"])

    def test_validation_blocks_invalid_hardware_item_codes(self):
        invalid_codes = ["", "001", "52", "Φ", "φ", "直径", "尺寸", "Φ20", "10x20", "20L*30W*5T"]

        for item_code in invalid_codes:
            with self.subTest(item_code=item_code):
                rows = [
                    {
                        "rowIndex": 1,
                        "item_code_full": item_code,
                        "item_name": "GuidePin",
                        "spec_raw": "20x120",
                        "qty": 2,
                        "brand": "MISUMI",
                    }
                ]

                result = DesignUploadValidationService.validate_preview_rows(rows, "M250230-P1", "hardware")

                self.assertTrue(result["errors"])
                self.assertTrue(any(item["field"] == "item_code_full" for item in result["riskItems"]))
                self.assertFalse(result["canImport"])

    def test_validation_keeps_steel_independent_from_hardware_item_code_rule(self):
        rows = [
            {
                "rowIndex": 1,
                "item_code_full": "",
                "item_name": "UpperPlate",
                "spec_raw": "100L*50W*10T",
                "qty": 1,
                "material_mark": "45#",
                "material_type": "plate",
                "weight": 1.2,
            }
        ]

        result = DesignUploadValidationService.validate_preview_rows(rows, "M260013-P3", "steel")

        self.assertEqual(result["errors"], [])
        self.assertTrue(result["canImport"])

    def test_validation_blocks_missing_mold_and_empty_details(self):
        result = DesignUploadValidationService.validate_preview_rows([], "", "hardware")

        self.assertTrue(result["errors"])
        self.assertIn("errors", result)
        self.assertIn("warnings", result)
        self.assertIn("riskItems", result)
        self.assertIn("suggestions", result)
        self.assertFalse(result["canImport"])

    def test_validation_flags_steel_specific_procurement_fields(self):
        rows = [
            {
                "rowIndex": 3,
                "item_code_full": "U1-01",
                "item_name": "UpperPlate",
                "spec_raw": "bad-size",
                "qty": 1,
                "material_mark": "",
                "material_type": "",
                "weight": None,
            }
        ]

        result = DesignUploadValidationService.validate_preview_rows(rows, "M260013-P3", "steel")

        self.assertTrue(result["errors"])
        self.assertTrue(any(item["field"] == "material_mark" for item in result["riskItems"]))
        self.assertTrue(any(item["field"] == "material_type" for item in result["riskItems"]))
        self.assertTrue(any(item["field"] == "weight" for item in result["riskItems"]))
        self.assertFalse(result["canImport"])

    def test_validation_warns_hardware_optional_matching_fields(self):
        rows = [
            {
                "rowIndex": 2,
                "item_code_full": "GP-20-120",
                "item_name": "GuidePin",
                "spec_raw": "20x120",
                "qty": 2,
                "unit": "pcs",
                "brand": "",
                "remark": "",
            }
        ]

        result = DesignUploadValidationService.validate_preview_rows(rows, "M250230-P1", "hardware")

        self.assertEqual(result["errors"], [])
        self.assertTrue(result["warnings"])
        self.assertTrue(any(item["severity"] == "warning" for item in result["riskItems"]))
        self.assertTrue(result["canImport"])


if __name__ == "__main__":
    unittest.main()
