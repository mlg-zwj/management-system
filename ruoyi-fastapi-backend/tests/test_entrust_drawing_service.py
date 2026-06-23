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
    async def test_attached_order_lookup_generates_preview_images_when_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            preview_path = Path(temp_dir) / "M250238-P4_A01.png"

            def fake_split(cad_root, mold_code):
                preview_path.write_bytes(b"preview")
                return [preview_path]

            async def fake_register(db, mold_code, part_code, path):
                return types.SimpleNamespace(id=11, file_path=str(path), file_3d=None)

            with (
                patch.object(drawing_service, "_split_attached_order_dwg_to_preview_images", side_effect=fake_split) as split_mock,
                patch.object(drawing_service, "_register_existing_preview_image", side_effect=fake_register),
            ):
                result = await drawing_service.lookup_drawings(
                    _NoRowsDb(),
                    "M250238-P4",
                    "A01",
                    cad_root=temp_dir,
                )

        split_mock.assert_called_once_with(temp_dir, "M250238-P4")
        self.assertEqual(
            result,
            [
                {
                    "part_code": "A01",
                    "found": True,
                    "source": "preview_image",
                    "download_url": "/entrust/drawing/download/11",
                    "file_path": str(preview_path),
                    "drawing_id": 11,
                    "file_3d": None,
                }
            ],
        )

    async def test_attached_order_lookup_does_not_resplit_when_mold_preview_exists(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            preview_dir = Path(temp_dir) / "M250238-P4_preview_images"
            preview_dir.mkdir()
            (preview_dir / "U2-02-M250238-P4.png").write_bytes(b"preview")
            (preview_dir / drawing_service.ATTACHED_ORDER_SPLIT_MARKER).write_text("done", encoding="utf-8")
            with patch.object(
                drawing_service,
                "_split_attached_order_dwg_to_preview_images",
                side_effect=AssertionError("已有同模号拆图完成标记时不应重复拆图"),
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

    def test_attached_order_preview_candidates_prefer_exact_part_name(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            preview_dir = Path(temp_dir) / "M250238-P4_preview_images"
            preview_dir.mkdir()
            exact = preview_dir / "U2-02.png"
            legacy = preview_dir / "U2-02-M250238-P4.png"
            duplicate = preview_dir / "U2-02(2).png"
            exact.write_bytes(b"exact")
            legacy.write_bytes(b"legacy")
            duplicate.write_bytes(b"duplicate")

            matches = drawing_service._iter_attached_order_preview_candidates(
                temp_dir,
                "M250238-P4",
                "U2-02",
            )

        self.assertEqual(matches[0].name, "U2-02.png")


if __name__ == "__main__":
    unittest.main()
