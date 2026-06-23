import io
import json
import sys
import tempfile
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

from openpyxl import Workbook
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

from module_admin.entity.do.design_upload_session_do import DesignUploadSession
from module_admin.service.hardware_drawing_service import HardwareDrawingService
from module_admin.service.design_upload_parse_service import DesignUploadParseService
from module_admin.service.design_upload_validation_service import DesignUploadValidationService


class DummyUploadFile:
    def __init__(self, filename: str, content: bytes):
        self.filename = filename
        self._content = content

    async def read(self):
        return self._content


class _FakeDb:
    def __init__(self):
        self.added = []
        self.flush_count = 0
        self.commit_count = 0

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        self.flush_count += 1
        if self.added:
            self.added[-1].id = 321

    async def commit(self):
        self.commit_count += 1
        if self.added and hasattr(self.added[-1], "expire"):
            self.added[-1].expire()


class _ExpiringDesignUploadSession:
    def __init__(self, **kwargs):
        object.__setattr__(self, "_data", dict(kwargs))
        object.__setattr__(self, "_expired", False)

    def expire(self):
        object.__setattr__(self, "_expired", True)

    def __getattr__(self, item):
        data = object.__getattribute__(self, "_data")
        if item not in data:
            raise AttributeError(item)
        if object.__getattribute__(self, "_expired"):
            raise AssertionError(f"expired attr accessed: {item}")
        return data[item]

    def __setattr__(self, key, value):
        object.__getattribute__(self, "_data")[key] = value


class DesignUploadParseServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_design_upload_session_has_required_fields(self):
        columns = DesignUploadSession.__table__.columns.keys()
        self.assertIn("file_name", columns)
        self.assertIn("sheet_type", columns)
        self.assertIn("mold_code", columns)
        self.assertIn("parsed_payload_json", columns)
        self.assertIn("warnings_json", columns)
        self.assertIn("errors_json", columns)
        self.assertIn("status", columns)

    async def test_build_parse_result_returns_card_payload(self):
        upload_file = DummyUploadFile(
            "M250230-P1-hardware.csv",
            "materialname,specification,qty,unit,remark\nGuidePin,20x120,2,pcs,test".encode("utf-8"),
        )

        with patch.object(DesignUploadParseService, "_match_hardware_drawing", return_value=None):
            result = await DesignUploadParseService.build_parse_result(
                db=None,
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        self.assertEqual(result.file_name, "M250230-P1-hardware.csv")
        self.assertEqual(result.sheet_type, "hardware")
        self.assertEqual(result.mold_code, "M250230-P1")
        self.assertTrue(result.mold_code_matched)
        self.assertEqual(len(result.preview_rows), 1)
        self.assertEqual(result.preview_rows[0]["item_name"], "GuidePin")
        self.assertEqual(result.preview_rows[0]["spec_raw"], "20x120")
        self.assertEqual(result.preview_rows[0]["qty"], 2.0)

    async def test_build_parse_result_rejects_invalid_filename(self):
        upload_file = DummyUploadFile(
            "design-upload.csv",
            "materialname,specification,qty,unit,remark\nGuidePin,20x120,2,pcs,test".encode("utf-8"),
        )

        result = await DesignUploadParseService.build_parse_result(
            db=None,
            file=upload_file,
            sheet_type="hardware",
            user_id=1,
        )

        self.assertFalse(result.can_import)
        self.assertTrue(result.errors)
        self.assertIn("文件名错误", result.errors[0])
        self.assertEqual(result.preview_rows, [])

    async def test_build_parse_result_supports_procurecrab_hardware_sheet_layout(self):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(["物料清单 - M260013.P3"])
        worksheet.append(["模具编号: M260013.P3  交期: 2026-05-06  供应商: 青岛邓澳模具制造有限公司  区域: 青岛"])
        worksheet.append(["序号", "料号", "品名", "规格", "数量", "单位", "单价", "备注"])
        worksheet.append([1, "HW-035", "-", "含code:LP-02", 4, "件", 0.73, ""])
        worksheet.append([2, "HW-036", "-", "52", 38, "件", 0.73, ""])
        worksheet.append(["合计", "", "", "", 42, "", "", ""])

        buffer = io.BytesIO()
        workbook.save(buffer)
        upload_file = DummyUploadFile("M260013-P3-五金清单.xlsx", buffer.getvalue())

        with patch.object(
            DesignUploadParseService,
            "_match_hardware_drawing",
            return_value={"item_name": "螺旋弹簧", "pdf_path": "D:/drawings/spiral-spring.pdf", "category": "螺旋弹簧"},
        ):
            result = await DesignUploadParseService.build_parse_result(
                db=None,
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        self.assertEqual(result.mold_code, "M260013-P3")
        self.assertEqual(len(result.preview_rows), 2)
        self.assertEqual(result.preview_rows[0]["item_code_full"], "HW-035")
        self.assertEqual(result.preview_rows[0]["item_name"], "-")
        self.assertEqual(result.preview_rows[0]["spec_raw"], "含code:LP-02")
        self.assertEqual(result.preview_rows[0]["qty"], 4.0)
        self.assertEqual(result.preview_rows[0]["unit"], "件")
        self.assertFalse(result.warnings)

    async def test_build_parse_result_supports_procurecrab_hardware_csv_layout(self):
        upload_file = DummyUploadFile(
            "M260013-P3--20260122五金.CSV",
            (
                "如您电脑上无法使用定制版EXCEL表格，那就只能用标准版表格,再用手工将数据复制到您公司的订购单格式中使用!,,,,,,,,,,,\n"
                "可以偿试下重新EXCEL2007 或装个WPS试，特别办公软件有些是绿色安装的,是无法调用的!,,,,,,,,,,,\n"
                "序号,名称,规格,数量(PCS),品牌,备注,,,,,,,\n"
                "001,黄色弹簧,SWF 12-30,6,-,-,,,,,,,\n"
                "002,黄色弹簧,SWF 14-30,8,-,-,,,,,,,\n"
            ).encode("gb18030"),
        )

        result = await DesignUploadParseService.build_parse_result(
            db=None,
            file=upload_file,
            sheet_type="hardware",
            user_id=1,
        )

        self.assertEqual(result.mold_code, "M260013-P3")
        self.assertEqual(len(result.preview_rows), 2)
        self.assertEqual(result.preview_rows[0]["item_code_full"], "")
        self.assertEqual(result.preview_rows[0]["item_name"], "黄色弹簧")
        self.assertEqual(result.preview_rows[0]["spec_raw"], "SWF 12-30")
        self.assertEqual(result.preview_rows[0]["qty"], 6.0)
        self.assertEqual(result.preview_rows[0]["brand"], "-")
        self.assertTrue(result.preview_rows[0]["drawing_match"])
        self.assertEqual(result.preview_rows[0]["drawing_flag"], "有图")
        self.assertFalse(result.warnings)

    async def test_build_parse_result_supports_hardware_headers_without_item_code(self):
        upload_file = DummyUploadFile(
            "M260013-P3-五金清单.CSV",
            (
                "名称,规格,数量,品牌,图纸,备注\n"
                "黄色弹簧,SWF 12-30,6,MISUMI,有图,常规件\n"
                "红色弹簧,SWM 10-30,4,-,-,-\n"
            ).encode("utf-8"),
        )

        with patch.object(DesignUploadParseService, "_match_hardware_drawing", return_value=None):
            result = await DesignUploadParseService.build_parse_result(
                db=None,
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        self.assertEqual(result.mold_code, "M260013-P3")
        self.assertEqual(len(result.preview_rows), 2)
        self.assertEqual(result.preview_rows[0]["item_code_full"], "")
        self.assertEqual(result.preview_rows[0]["item_name"], "黄色弹簧")
        self.assertEqual(result.preview_rows[0]["spec_raw"], "SWF 12-30")
        self.assertEqual(result.preview_rows[0]["qty"], 6.0)
        self.assertEqual(result.preview_rows[0]["brand"], "MISUMI")
        self.assertEqual(result.preview_rows[0]["drawing_flag"], "有图")
        self.assertEqual(result.preview_rows[0]["remark"], "常规件")
        self.assertFalse(result.warnings)

    async def test_build_parse_result_detects_hardware_material_type(self):
        upload_file = DummyUploadFile(
            "M260032-P1-五金清单.CSV",
            (
                "名称,规格,数量,品牌,图纸,备注\n"
                "厂内标准导柱,SGPH 25-140,8,MISUMI,-,-\n"
                "内导柱,R-BZ-001,2,-,-,-\n"
                "附图订购支架,ABC-01,1,-,-,-\n"
                "压板,ABC-02,1,-,-,需要附图订购\n"
                "等高套筒,ABC-03,3,MISUMI,-,-\n"
            ).encode("utf-8"),
        )

        with patch.object(DesignUploadParseService, "_match_hardware_drawing", return_value=None):
            result = await DesignUploadParseService.build_parse_result(
                db=None,
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        self.assertEqual(result.mold_code, "M260032-P1")
        self.assertEqual(
            [row["material_type"] for row in result.preview_rows],
            ["厂内标准", "厂内标准", "附图订购", "附图订购", "米思米"],
        )

    def test_detect_hardware_material_type_treats_mold_token_as_attached_order(self):
        self.assertEqual(
            DesignUploadParseService._detect_hardware_material_type(
                {"item_name": "顶料销", "spec_raw": "M250238-P4-A01", "remark": ""}
            ),
            "附图订购",
        )
        self.assertEqual(
            DesignUploadParseService._detect_hardware_material_type(
                {"item_name": "饭金件", "spec_raw": "M250238-P", "remark": ""}
            ),
            "附图订购",
        )

    async def test_build_parse_result_keeps_attached_order_out_of_drawing_databases(self):
        upload_file = DummyUploadFile(
            "M260032-P1-五金清单.CSV",
            (
                "名称,规格,数量,品牌,图纸,备注\n"
                "附图订购支架,ABC-01,1,-,有图,-\n"
                "压板,ABC-02,1,-,-,需要附图订购\n"
            ).encode("utf-8"),
        )

        with patch.object(
            DesignUploadParseService,
            "_match_hardware_drawing",
            side_effect=AssertionError("附图订购不应走旧图纸库匹配"),
        ):
            result = await DesignUploadParseService.build_parse_result(
                db=None,
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        self.assertEqual(result.preview_rows[0]["material_type"], "附图订购")
        self.assertEqual(result.preview_rows[0]["drawing_flag"], "无图")
        self.assertFalse(result.preview_rows[0]["drawing_match"])
        self.assertNotIn("drawing_preview_url", result.preview_rows[0])
        self.assertEqual(result.preview_rows[1]["material_type"], "附图订购")
        self.assertEqual(result.preview_rows[1]["drawing_flag"], "无图")
        self.assertFalse(result.preview_rows[1]["drawing_match"])

    async def test_build_parse_result_matches_attached_order_preview_image(self):
        upload_file = DummyUploadFile(
            "M250239-P2-五金清单.CSV",
            (
                "名称,规格,数量,品牌,图纸,备注\n"
                "附图订购M250239-P2-B03,附图订购,1,-,-,-\n"
            ).encode("utf-8"),
        )

        async def fake_lookup_drawings(db, mold_code, part_codes, cad_root=None):
            self.assertIs(db, fake_db)
            self.assertEqual(mold_code, "M250239-P2")
            self.assertEqual(part_codes, "B03")
            self.assertTrue(str(cad_root).endswith("附图订购"))
            return [
                {
                    "part_code": "B03",
                    "found": True,
                    "source": "preview_image",
                    "download_url": "/entrust/drawing/download/88",
                    "file_path": r"D:\hardware\附图订购\M250239-P2\B03.png",
                    "drawing_id": 88,
                }
            ]

        fake_db = object()
        with (
            patch.object(DesignUploadParseService, "_get_duplicate_upload_context", AsyncMock(return_value={"isDuplicate": False, "requestNo": None})),
            patch("module_entrust.service.drawing_service.lookup_drawings", side_effect=fake_lookup_drawings),
        ):
            result = await DesignUploadParseService.build_parse_result(
                db=fake_db,
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        row = result.preview_rows[0]
        self.assertEqual(row["material_type"], "附图订购")
        self.assertEqual(row["attached_part_code"], "B03")
        self.assertEqual(row["drawing_flag"], "有图")
        self.assertTrue(row["drawing_match"])
        self.assertEqual(row["drawing_source"], "附图订购")
        self.assertEqual(row["drawing_id"], 88)
        self.assertEqual(row["drawing_file_path"], r"D:\hardware\附图订购\M250239-P2\B03.png")
        self.assertEqual(row["drawing_pdf"], r"D:\hardware\附图订购\M250239-P2\B03.png")
        self.assertEqual(row["drawing_file_name"], "B03.png")
        self.assertEqual(row["drawing_preview_url"], "/entrust/drawing/preview-file/88")
        self.assertEqual(row["drawing_download_url"], "/entrust/drawing/download/88")

    def test_extract_attached_order_part_code_supports_short_mold_names(self):
        row = {
            "item_name": "附图订购239-P1-C01",
            "spec_raw": "",
            "item_code_full": "",
            "remark": "",
        }

        self.assertEqual(DesignUploadParseService._extract_attached_order_part_code(row, "M250239-P1"), "C01")

    def test_extract_attached_order_part_code_supports_part_before_mold(self):
        self.assertEqual(
            DesignUploadParseService._extract_attached_order_part_code(
                {"item_name": "ejector", "spec_raw": "A01-M250238-P4", "remark": ""},
                "M250238-P4",
            ),
            "A01",
        )
        self.assertEqual(
            DesignUploadParseService._extract_attached_order_part_code(
                {"item_name": "spacer", "spec_raw": "U2-02-M250238-P4", "remark": ""},
                "M250238-P4",
            ),
            "U2-02",
        )

    def test_extract_attached_order_part_code_supports_mold_token_without_phase_number(self):
        self.assertEqual(
            DesignUploadParseService._extract_attached_order_part_code(
                {"item_name": "ejector", "spec_raw": "M250238-P-A01", "remark": ""},
                "M250238-P4",
            ),
            "A01",
        )

    async def test_build_parse_result_matches_standard_hardware_drawing_by_spec(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            standard_dir = Path(temp_dir)
            drawing_file = standard_dir / "R-BZ-001-25内导柱压片.png"
            drawing_file.write_bytes(b"fake-image")
            upload_file = DummyUploadFile(
                "M260032-P1-五金清单.CSV",
                (
                    "名称,规格,数量,品牌,图纸,备注\n"
                    "内导柱,R-BZ-001,2,-,无图,-\n"
                    "内导套,R-BZ-999,2,-,有图,-\n"
                ).encode("utf-8"),
            )

            with (
                patch.object(DesignUploadParseService, "STANDARD_HARDWARE_DRAWING_DIR", standard_dir),
                patch.object(DesignUploadParseService, "_match_hardware_drawing", return_value=None),
            ):
                result = await DesignUploadParseService.build_parse_result(
                    db=None,
                    file=upload_file,
                    sheet_type="hardware",
                    user_id=1,
                )

        self.assertEqual(result.preview_rows[0]["material_type"], "厂内标准")
        self.assertEqual(result.preview_rows[0]["drawing_flag"], "有图")
        self.assertEqual(result.preview_rows[0]["drawing_file_name"], "R-BZ-001-25内导柱压片.png")
        self.assertIn("standard-drawing-preview", result.preview_rows[0]["drawing_preview_url"])
        self.assertEqual(result.preview_rows[1]["material_type"], "厂内标准")
        self.assertEqual(result.preview_rows[1]["drawing_flag"], "无图")
        self.assertFalse(result.preview_rows[1]["drawing_match"])

    async def test_build_parse_result_ignores_standard_hardware_load_drawing_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            standard_dir = Path(temp_dir)
            load_file = standard_dir / "R-BZ-001-负载图.png"
            normal_file = standard_dir / "R-BZ-001-25内导柱压片.png"
            load_file.write_bytes(b"fake-load-image")
            normal_file.write_bytes(b"fake-image")
            upload_file = DummyUploadFile(
                "M260032-P1-五金清单.CSV",
                (
                    "名称,规格,数量,品牌,图纸,备注\n"
                    "内导柱,R-BZ-001,2,-,无图,-\n"
                ).encode("utf-8"),
            )

            with patch.object(DesignUploadParseService, "STANDARD_HARDWARE_DRAWING_DIR", standard_dir):
                result = await DesignUploadParseService.build_parse_result(
                    db=None,
                    file=upload_file,
                    sheet_type="hardware",
                    user_id=1,
                )
                resolved_load_file = DesignUploadParseService.resolve_standard_hardware_drawing_file(load_file.name)

        self.assertEqual(result.preview_rows[0]["drawing_flag"], "有图")
        self.assertEqual(result.preview_rows[0]["drawing_file_name"], normal_file.name)
        self.assertIsNone(resolved_load_file)

    async def test_build_parse_result_matches_misumi_drawing_by_spec(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            quotation_dir = Path(temp_dir) / "报价数据库"
            json_dir = quotation_dir / "螺旋弹簧" / "output_json"
            pdf_dir = quotation_dir / "螺旋弹簧" / "output_pdf"
            json_dir.mkdir(parents=True)
            pdf_dir.mkdir(parents=True)
            (json_dir / "矩形螺旋弹簧－SWF.json").write_text(
                json.dumps(
                    {
                        "item_name": "矩形螺旋弹簧－SWF",
                        "catalog_types": ["SWF 12-30", "SWF"],
                        "additional_codes": [],
                        "source_file": "矩形螺旋弹簧－SWF.pdf",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (pdf_dir / "矩形螺旋弹簧－SWF.pdf").write_bytes(b"%PDF-1.4")
            upload_file = DummyUploadFile(
                "M260032-P1-五金清单.CSV",
                (
                    "名称,规格,数量,品牌,图纸,备注\n"
                    "黄色弹簧,SWF 12-30,6,MISUMI,-,-\n"
                    "未知件,ZZZ 1,1,MISUMI,有图,-\n"
                ).encode("utf-8"),
            )

            with patch.object(HardwareDrawingService, "QUOTATION_DB_DIR", quotation_dir):
                result = await DesignUploadParseService.build_parse_result(
                    db=None,
                    file=upload_file,
                    sheet_type="hardware",
                    user_id=1,
                )

        self.assertEqual(result.preview_rows[0]["material_type"], "米思米")
        self.assertEqual(result.preview_rows[0]["drawing_flag"], "有图")
        self.assertEqual(result.preview_rows[0]["drawing_source"], "米思米")
        self.assertEqual(result.preview_rows[0]["drawing_file_name"], "矩形螺旋弹簧－SWF.pdf")
        self.assertEqual(result.preview_rows[0]["drawing_part_category"], "螺旋弹簧")
        self.assertIn("misumi-drawing-preview", result.preview_rows[0]["drawing_preview_url"])
        self.assertEqual(result.preview_rows[1]["material_type"], "米思米")
        self.assertEqual(result.preview_rows[1]["drawing_flag"], "无图")
        self.assertFalse(result.preview_rows[1]["drawing_match"])

    async def test_build_parse_result_ignores_misumi_load_drawing_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            quotation_dir = Path(temp_dir) / "报价数据库"
            json_dir = quotation_dir / "螺旋弹簧" / "output_json"
            pdf_dir = quotation_dir / "螺旋弹簧" / "output_pdf"
            json_dir.mkdir(parents=True)
            pdf_dir.mkdir(parents=True)
            (json_dir / "矩形螺旋弹簧负载图.json").write_text(
                json.dumps(
                    {
                        "item_name": "矩形螺旋弹簧负载图",
                        "catalog_types": ["SWF"],
                        "additional_codes": [],
                        "source_file": "矩形螺旋弹簧负载图.pdf",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (json_dir / "矩形螺旋弹簧－SWF.json").write_text(
                json.dumps(
                    {
                        "item_name": "矩形螺旋弹簧－SWF",
                        "catalog_types": ["SWF 16-75", "SWF"],
                        "additional_codes": [],
                        "source_file": "矩形螺旋弹簧－SWF.pdf",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            load_pdf = pdf_dir / "矩形螺旋弹簧负载图.pdf"
            normal_pdf = pdf_dir / "矩形螺旋弹簧－SWF.pdf"
            load_pdf.write_bytes(b"%PDF-1.4 load")
            normal_pdf.write_bytes(b"%PDF-1.4 normal")
            upload_file = DummyUploadFile(
                "M260032-P1-五金清单.CSV",
                (
                    "名称,规格,数量,品牌,图纸,备注\n"
                    "黄色弹簧,SWF 16-75,4,MISUMI,-,-\n"
                ).encode("utf-8"),
            )

            with patch.object(HardwareDrawingService, "QUOTATION_DB_DIR", quotation_dir):
                result = await DesignUploadParseService.build_parse_result(
                    db=None,
                    file=upload_file,
                    sheet_type="hardware",
                    user_id=1,
                )
                resolved_load_file = HardwareDrawingService.resolve_misumi_drawing_file("螺旋弹簧", load_pdf.name)

        self.assertEqual(result.preview_rows[0]["drawing_flag"], "有图")
        self.assertEqual(result.preview_rows[0]["drawing_file_name"], normal_pdf.name)
        self.assertNotIn("负载图", result.preview_rows[0]["drawing_name"])
        self.assertIsNone(resolved_load_file)

    async def disabled_test_build_parse_result_supports_legacy_steel_sheet_layout(self):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(["", "", "", "", "", "", "", "", "", "", ""])
        worksheet.append([1, "U1-01", "Upper Plate", "45#", "1400L*1450W*40T", 1, "", "", "", "", ""])
        worksheet.append([2, "U2-01", "Upper Foot", "45#", "47L*1050W*81T", 2, "", "", "", "", ""])

        buffer = io.BytesIO()
        workbook.save(buffer)
        upload_file = DummyUploadFile("M260013-P3--20260122-material.xlsx", buffer.getvalue())

        result = await DesignUploadParseService.build_parse_result(
            db=None,
            file=upload_file,
            sheet_type="steel",
            user_id=1,
        )

        self.assertEqual(result.mold_code, "M260013-P3")
        self.assertEqual(len(result.preview_rows), 2)
        self.assertEqual(result.preview_rows[0]["item_code_full"], "U1-01")
        self.assertEqual(result.preview_rows[0]["item_name"], "Upper Plate")
        self.assertEqual(result.preview_rows[0]["material_mark"], "45#")
        self.assertEqual(result.preview_rows[0]["spec_raw"], "1400L*1450W*40T")
        self.assertEqual(result.preview_rows[0]["qty"], 1.0)
        self.assertEqual(result.preview_rows[0]["material_type"], "方料")
        self.assertEqual(result.preview_rows[0]["brand"], "国产")
        self.assertEqual(result.preview_rows[0]["post_treatment"], "否")
        self.assertEqual(result.preview_rows[0]["weight"], 637.42)
        self.assertEqual(result.preview_rows[1]["item_name"], "Upper Foot")

    async def test_build_parse_result_extracts_steel_technical_requirements(self):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(["技术要求"])
        worksheet.append(["1. flatness <= 0.2"])
        worksheet.append(["2. chamfer by note"])
        worksheet.append(["序号", "编码", "名称", "材质", "规格", "数量"])
        worksheet.append([1, "U1-01", "Upper Plate", "45#", "1400L*1450W*40T", 1])

        buffer = io.BytesIO()
        workbook.save(buffer)
        upload_file = DummyUploadFile("M260013-P3--20260122-material.xlsx", buffer.getvalue())

        result = await DesignUploadParseService.build_parse_result(
            db=None,
            file=upload_file,
            sheet_type="steel",
            user_id=1,
        )

        self.assertEqual(result.tech_requirements["requirements"][0], "1. flatness <= 0.2")
        self.assertEqual(result.tech_requirements["tolerance_table"][0]["length_tol"], "+0.3/+0.6")
        self.assertEqual(result.preview_rows[0]["tech_requirements"]["requirements"][0], "1. flatness <= 0.2")

    async def test_build_parse_result_uses_density_master_for_steel_weight(self):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(["序号", "编码", "名称", "材质", "规格", "数量"])
        worksheet.append([1, "U1-01", "Upper Plate", "SKH-51", "100L*100W*10T", 1])

        buffer = io.BytesIO()
        workbook.save(buffer)
        upload_file = DummyUploadFile("M260013-P3--20260122-material.xlsx", buffer.getvalue())

        with (
            patch.object(
                DesignUploadParseService,
                "_load_steel_density_map",
                AsyncMock(return_value={"SKH-51": 8.25}),
            ),
            patch.object(
                DesignUploadParseService,
                "_get_existing_purchase_context",
                AsyncMock(return_value={"hasExistingPurchaseContext": False, "existingOrders": None}),
            ),
        ):
            result = await DesignUploadParseService.build_parse_result(
                db=object(),
                file=upload_file,
                sheet_type="steel",
                user_id=1,
            )

        self.assertEqual(result.preview_rows[0]["weight"], 0.82)
        self.assertTrue(result.can_import)

    async def test_build_parse_result_parses_steel_process_fields_from_two_row_header(self):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(["瑞利杰金属有限公司"])
        worksheet.append(["", "", "", "模具材料备料清单"])
        worksheet.append(["客户", "", "", "模具编号", "", "", "", "料号", "", "", "", "", "工程类别", "", "单工程"])
        worksheet.append(["序号", "代码", "名称", "材质", "规格", "数量", "加工方式", "", "", "热处理", "", "供应商", "判定", "", "备注"])
        worksheet.append(["", "", "", "", "", "", "铣面", "研磨", "倒角C", "度数", "深冷", "", "OK", "NG", ""])
        worksheet.append([1, "U1-01", "上托板", "45#", "1400L*1450W*40T", 1, 6, 2, 0, "-", None, None, None, None, None])

        buffer = io.BytesIO()
        workbook.save(buffer)
        upload_file = DummyUploadFile("M260013-P3--20260122-material.xlsx", buffer.getvalue())

        with (
            patch.object(
                DesignUploadParseService,
                "_load_steel_density_map",
                AsyncMock(return_value={"45#": 7.85}),
            ),
            patch.object(
                DesignUploadParseService,
                "_get_duplicate_upload_context",
                AsyncMock(return_value={"isDuplicate": False, "requestNo": None}),
            ),
        ):
            result = await DesignUploadParseService.build_parse_result(
                db=object(),
                file=upload_file,
                sheet_type="steel",
                user_id=1,
            )

        self.assertEqual(len(result.preview_rows), 1)
        self.assertEqual(result.preview_rows[0]["milling_surface"], "6")
        self.assertEqual(result.preview_rows[0]["grinding"], "2")
        self.assertEqual(result.preview_rows[0]["chamfer_c"], "0")
        self.assertEqual(result.preview_rows[0]["angle_degree"], "-")
        self.assertEqual(result.preview_rows[0]["deep_cooling"], "")

    def test_dedupe_current_file_codes_filters_same_normalized_code_with_same_content(self):
        rows = [
            {"rowIndex": 1, "item_code_full": "A0-123", "item_name": "Pin", "spec_raw": "10x20", "qty": 1},
            {"rowIndex": 2, "item_code_full": "AO123", "item_name": "Pin", "spec_raw": "10x20", "qty": 1.0},
        ]

        cleaned, report = DesignUploadParseService._dedupe_current_file_codes(rows)

        self.assertEqual(len(cleaned), 1)
        self.assertIn("duplicate item code filtered", report[0])

    def test_dedupe_current_file_codes_warns_same_normalized_code_with_different_content(self):
        rows = [
            {"rowIndex": 1, "item_code_full": "A0-123", "item_name": "Pin", "spec_raw": "10x20", "qty": 1},
            {"rowIndex": 2, "item_code_full": "AO123", "item_name": "Pin", "spec_raw": "10x30", "qty": 1},
        ]

        cleaned, report = DesignUploadParseService._dedupe_current_file_codes(rows)

        self.assertEqual(len(cleaned), 2)
        self.assertIn("suspicious duplicated item code", report[0])

    def test_calculate_steel_weight_kg_matches_procurecrab_round_and_ring_formulas(self):
        round_weight = DesignUploadParseService._calculate_steel_weight_kg("45#", "Φ10*100", 2, density=7.85)
        ring_weight = DesignUploadParseService._calculate_steel_weight_kg("45#", "Φ20*10*100", 1, density=7.85)

        self.assertEqual(round_weight, 0.12)
        self.assertEqual(ring_weight, 0.18)

    async def test_load_steel_density_map_reads_material_density_table(self):
        class _FakeResult:
            def all(self):
                return [
                    ("SKH-51", 8.25),
                    ("45#", 7.85),
                ]

        class _FakeDb:
            async def execute(self, query):
                query_text = str(query)
                if "material_density" not in query_text:
                    raise AssertionError(query_text)
                return _FakeResult()

        density_map = await DesignUploadParseService._load_steel_density_map(_FakeDb())

        self.assertEqual(density_map["SKH-51"], 8.25)
        self.assertEqual(density_map["45#"], 7.85)

    def test_match_density_returns_none_when_authority_table_has_no_match(self):
        density = DesignUploadParseService._match_density("UNKNOWN-MARK", {"SKH-51": 8.25})
        self.assertIsNone(density)

    def test_clean_material_mark_returns_uppercase_storage_value(self):
        self.assertEqual(DesignUploadParseService._clean_material_mark(" Cr12MoV "), "CR12MOV")
        self.assertEqual(DesignUploadParseService._clean_material_mark("ｓｋｈ－５１"), "SKH-51")

    def test_calculate_steel_weight_kg_keeps_quantity_in_total_weight(self):
        weight = DesignUploadParseService._calculate_steel_weight_kg("45#", "100L*50W*10T", 3, density=7.85)
        self.assertEqual(weight, 1.18)

    def test_calculate_steel_weight_kg_rejects_dimension_suffix_on_middle_value(self):
        weight = DesignUploadParseService._calculate_steel_weight_kg(
            "CR12MOV",
            "706.526L*705.79L*70.46T",
            1,
            density=7.85,
        )
        self.assertIsNone(weight)

    def test_calculate_line_count_counts_preview_rows(self):
        self.assertEqual(DesignUploadParseService._calculate_line_count([{"qty": 1}, {"qty": 2}]), 2)
        self.assertEqual(DesignUploadParseService._calculate_line_count([]), 0)

    def test_build_default_expected_date_uses_line_count_threshold(self):
        with patch("module_admin.service.design_upload_parse_service.datetime") as mock_datetime:
            mock_now = datetime(2026, 5, 30, 12, 0, 0)
            mock_datetime.now.return_value = mock_now
            mock_datetime.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)

            self.assertEqual(DesignUploadParseService._build_default_expected_date(9), "2026-06-01")
            self.assertEqual(DesignUploadParseService._build_default_expected_date(10), "2026-06-02")

    def test_build_default_expected_date_uses_sheet_and_order_type_rules(self):
        with patch("module_admin.service.design_upload_parse_service.datetime") as mock_datetime:
            mock_now = datetime(2026, 5, 30, 12, 0, 0)
            mock_datetime.now.return_value = mock_now
            mock_datetime.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)

            self.assertEqual(
                DesignUploadParseService.build_default_expected_date("steel", "new_model", None, 9),
                "2026-06-01",
            )
            self.assertEqual(
                DesignUploadParseService.build_default_expected_date("steel", "repair_other", None, 9),
                "2026-05-31",
            )
            self.assertEqual(
                DesignUploadParseService.build_default_expected_date("steel", "repair_other", None, 10),
                "2026-06-02",
            )
            self.assertEqual(
                DesignUploadParseService.build_default_expected_date("hardware", "new_model", None, 1),
                "2026-06-14",
            )
            self.assertEqual(
                DesignUploadParseService.build_default_expected_date("hardware", "repair_other", None, 1),
                "2026-06-04",
            )

    async def test_build_parse_result_expected_date_ignores_qty_sum(self):
        upload_file = DummyUploadFile(
            "M250230-P1-hardware.csv",
            "materialname,specification,qty,unit,remark\nGuidePin,20x120,20,pcs,test".encode("utf-8"),
        )

        with (
            patch.object(DesignUploadParseService, "_match_hardware_drawing", return_value=None),
            patch("module_admin.service.design_upload_parse_service.datetime") as mock_datetime,
        ):
            mock_datetime.now.return_value = datetime(2026, 5, 30, 12, 0, 0)
            result = await DesignUploadParseService.build_parse_result(
                db=None,
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        self.assertEqual(len(result.preview_rows), 1)
        self.assertEqual(result.total_quantity, 20.0)
        self.assertEqual(result.expected_date, "2026-06-14")

    async def disabled_test_build_parse_result_includes_existing_orders_summary(self):
        upload_file = DummyUploadFile(
            "M250230-P1-hardware.csv",
            "materialname,specification,qty,unit,remark\nGuidePin,20x120,2,pcs,test".encode("utf-8"),
        )

        with patch.object(
            DesignUploadParseService,
            "_get_existing_purchase_context",
            AsyncMock(return_value={
                "hasExistingPurchaseContext": True,
                "existingOrders": {
                    "orders": [
                        {
                            "requestNo": "PR202605070001",
                            "status": "待下单",
                            "itemCount": 64,
                            "createdAt": "2026-05-07 11:00",
                            "hint": "有1项物料已下单生产中，只能追加新增物料",
                        }
                    ]
                },
            }),
        ):
            result = await DesignUploadParseService.build_parse_result(
                db=object(),
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        self.assertTrue(result.has_existing_purchase_context)
        self.assertEqual(result.existing_orders["orders"][0]["requestNo"], "PR202605070001")
        self.assertIn("只能追加", result.existing_orders["orders"][0]["hint"])

    async def test_build_parse_result_blocks_missing_density(self):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(["搴忓彿", "缂栫爜", "鍚嶇О", "鏉愯川", "瑙勬牸", "鏁伴噺"])
        worksheet.append([1, "U1-01", "Upper Plate", "SKH-51", "100L*100W*10T", 1])

        buffer = io.BytesIO()
        workbook.save(buffer)
        upload_file = DummyUploadFile("M260013-P3--20260122-material.xlsx", buffer.getvalue())

        with (
            patch.object(DesignUploadParseService, "_load_steel_density_map", AsyncMock(return_value={})),
            patch.object(
                DesignUploadParseService,
                "_get_duplicate_upload_context",
                AsyncMock(return_value={"isDuplicate": False, "requestNo": None}),
            ),
        ):
            result = await DesignUploadParseService.build_parse_result(
                db=object(),
                file=upload_file,
                sheet_type="steel",
                user_id=1,
            )

        self.assertFalse(result.can_import)
        self.assertTrue(result.errors)
        self.assertIn("未维护密度", result.errors[0])

    async def test_build_parse_result_blocks_duplicate_upload_context(self):
        upload_file = DummyUploadFile(
            "M250230-P1-hardware.csv",
            "materialname,specification,qty,unit,remark\nGuidePin,20x120,2,pcs,test".encode("utf-8"),
        )

        with patch.object(
            DesignUploadParseService,
            "_get_duplicate_upload_context",
            AsyncMock(return_value={"isDuplicate": True, "requestNo": "PR202605070001"}),
        ):
            result = await DesignUploadParseService.build_parse_result(
                db=object(),
                file=upload_file,
                sheet_type="hardware",
                user_id=1,
            )

        self.assertFalse(result.can_import)
        self.assertTrue(result.duplicate_upload)
        self.assertEqual(result.duplicate_request_no, "PR202605070001")

    async def test_duplicate_upload_context_batches_historical_detail_lookup(self):
        class _FakeResult:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

            def scalars(self):
                return self

        class _FakeDb:
            def __init__(self):
                self.execute_count = 0

            async def execute(self, query):
                self.execute_count += 1
                if self.execute_count == 1:
                    return _FakeResult([])
                if self.execute_count == 2:
                    return _FakeResult([
                        types.SimpleNamespace(id=2, request_no="PR-MATCH"),
                        types.SimpleNamespace(id=1, request_no="PR-OLD"),
                    ])
                return _FakeResult([
                    types.SimpleNamespace(
                        request_id=1,
                        mold_no="M250230-P1",
                        material_no="OLD",
                        material_name="Old Part",
                        specification="1x1",
                        material_mark="",
                        material_type="",
                        brand="",
                        post_treatment="",
                        quantity=1,
                        unit="pcs",
                        milling_surface="",
                        grinding="",
                        chamfer_c="",
                        angle_degree="",
                        deep_cooling="",
                    ),
                    types.SimpleNamespace(
                        request_id=2,
                        mold_no="M250230-P1",
                        material_no="GP-20-120",
                        material_name="GuidePin",
                        specification="20x120",
                        material_mark="",
                        material_type="",
                        brand="MISUMI",
                        post_treatment="",
                        quantity=2,
                        unit="pcs",
                        milling_surface="",
                        grinding="",
                        chamfer_c="",
                        angle_degree="",
                        deep_cooling="",
                    ),
                ])

        fake_db = _FakeDb()
        result = await DesignUploadParseService._get_duplicate_upload_context(
            fake_db,
            "hardware",
            "M250230-P1",
            [
                {
                    "item_code_full": "GP-20-120",
                    "item_name": "GuidePin",
                    "spec_raw": "20x120",
                    "material_mark": "",
                    "material_type": "",
                    "brand": "MISUMI",
                    "post_treatment": "",
                    "qty": 2,
                    "unit": "pcs",
                    "milling_surface": "",
                    "grinding": "",
                    "chamfer_c": "",
                    "angle_degree": "",
                    "deep_cooling": "",
                }
            ],
        )

        self.assertEqual(fake_db.execute_count, 3)
        self.assertTrue(result["isDuplicate"])
        self.assertEqual(result["requestNo"], "PR-MATCH")

    async def test_duplicate_upload_context_checks_pending_design_drafts(self):
        class _FakeResult:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

            def scalars(self):
                return self

        class _FakeDb:
            async def execute(self, query):
                return _FakeResult([
                    types.SimpleNamespace(
                        id=3,
                        draft_no="DOD20260611140512",
                        converted_request_no=None,
                        mold_code="M250230-P1",
                        parsed_payload_json=json.dumps([
                            {
                                "item_code_full": "GP-20-120",
                                "item_name": "GuidePin",
                                "spec_raw": "20x120",
                                "material_mark": "",
                                "material_type": "",
                                "brand": "MISUMI",
                                "post_treatment": "",
                                "qty": 2,
                                "unit": "pcs",
                                "milling_surface": "",
                                "grinding": "",
                                "chamfer_c": "",
                                "angle_degree": "",
                                "deep_cooling": "",
                            }
                        ]),
                    )
                ])

        result = await DesignUploadParseService._get_duplicate_upload_context(
            _FakeDb(),
            "hardware",
            "M250230-P1",
            [
                {
                    "item_code_full": "GP-20-120",
                    "item_name": "GuidePin",
                    "spec_raw": "20x120",
                    "material_mark": "",
                    "material_type": "",
                    "brand": "MISUMI",
                    "post_treatment": "",
                    "qty": 2,
                    "unit": "pcs",
                    "milling_surface": "",
                    "grinding": "",
                    "chamfer_c": "",
                    "angle_degree": "",
                    "deep_cooling": "",
                }
            ],
        )

        self.assertTrue(result["isDuplicate"])
        self.assertEqual(result["requestNo"], "DOD20260611140512")

    async def test_duplicate_upload_context_prefers_converted_request_no_for_draft(self):
        class _FakeResult:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

            def scalars(self):
                return self

        class _FakeDb:
            async def execute(self, query):
                return _FakeResult([
                    types.SimpleNamespace(
                        id=4,
                        draft_no="DOD20260611140512",
                        converted_request_no="PR20260613162503",
                        mold_code="M250230-P1",
                        parsed_payload_json=json.dumps([
                            {
                                "item_code_full": "GP-20-120",
                                "item_name": "GuidePin",
                                "spec_raw": "20x120",
                                "material_mark": "",
                                "material_type": "",
                                "brand": "MISUMI",
                                "post_treatment": "",
                                "qty": 2,
                                "unit": "pcs",
                                "milling_surface": "",
                                "grinding": "",
                                "chamfer_c": "",
                                "angle_degree": "",
                                "deep_cooling": "",
                            }
                        ]),
                    )
                ])

        result = await DesignUploadParseService._get_duplicate_upload_context(
            _FakeDb(),
            "hardware",
            "M250230-P1",
            [
                {
                    "item_code_full": "GP-20-120",
                    "item_name": "GuidePin",
                    "spec_raw": "20x120",
                    "material_mark": "",
                    "material_type": "",
                    "brand": "MISUMI",
                    "post_treatment": "",
                    "qty": 2,
                    "unit": "pcs",
                    "milling_surface": "",
                    "grinding": "",
                    "chamfer_c": "",
                    "angle_degree": "",
                    "deep_cooling": "",
                }
            ],
        )

        self.assertTrue(result["isDuplicate"])
        self.assertEqual(result["requestNo"], "PR20260613162503")

    async def test_parse_upload_services_reads_session_id_before_commit_expiration(self):
        fake_db = _FakeDb()
        parse_result = types.SimpleNamespace(
            session_id=0,
            file_name="M250230-P1-hardware.csv",
            sheet_type="hardware",
            mold_code="M250230-P1",
            preview_rows=[{"materialName": "GuidePin"}],
            warnings=[],
            errors=[],
        )

        with (
            patch.object(DesignUploadParseService, "build_parse_result", AsyncMock(return_value=parse_result)),
            patch("module_admin.service.design_upload_parse_service.DesignUploadSession", _ExpiringDesignUploadSession),
        ):
            result = await DesignUploadParseService.parse_upload_services(
                db=fake_db,
                file=DummyUploadFile("ignored.csv", b""),
                sheet_type="hardware",
                user_id=1,
            )

        self.assertEqual(result.session_id, 321)
        self.assertEqual(fake_db.flush_count, 1)
        self.assertEqual(fake_db.commit_count, 1)

    def test_validation_flags_empty_specification(self):
        rows = [{"materialName": "GuidePin", "specification": "", "quantity": 1}]
        result = DesignUploadValidationService.validate_preview_rows(rows, "M250230-P1", "hardware")
        self.assertTrue(result["warnings"])
        self.assertGreater(len(result["warnings"][0]), 0)


if __name__ == "__main__":
    unittest.main()
