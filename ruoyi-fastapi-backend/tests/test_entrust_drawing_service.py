import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

from module_entrust.service import drawing_service


class _NoRowsResult:
    def scalar_one_or_none(self):
        return None


class _NoRowsDb:
    async def execute(self, statement):
        return _NoRowsResult()


class EntrustDrawingServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_attached_order_lookup_does_not_generate_preview_images(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(
                drawing_service,
                "_split_attached_order_dwg_to_preview_images",
                side_effect=AssertionError("附图订购查找不应自动生成 png"),
            ):
                result = await drawing_service.lookup_drawings(
                    _NoRowsDb(),
                    "M250238-P4",
                    "A01",
                    cad_root=temp_dir,
                )

        self.assertEqual(
            result,
            [
                {
                    "part_code": "A01",
                    "found": False,
                    "message": "附图订购未找到可预览图片: A01",
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
