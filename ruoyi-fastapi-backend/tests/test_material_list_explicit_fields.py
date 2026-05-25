from pathlib import Path
import unittest


class MaterialListExplicitFieldsTestCase(unittest.TestCase):
    def test_material_list_uses_explicit_part_binding_fields(self):
        source = Path("ruoyi-fastapi-backend/module_admin/dao/material_dao.py").read_text(encoding="utf-8")

        self.assertIn("bound_part.part_no.label('board_part_code')", source)
        self.assertIn("bound_part.part_name.label('board_part_name')", source)
        self.assertNotIn("derived_part", source)
        self.assertNotIn("split_part(identity_key", source)
        self.assertNotIn("part:([^|]+)", source)


if __name__ == "__main__":
    unittest.main()
