import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass

loguru_stub = types.ModuleType("loguru")
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules["loguru"] = loguru_stub

log_util_stub = types.ModuleType("utils.log_util")
log_util_stub.logger = loguru_stub.logger
sys.modules["utils.log_util"] = log_util_stub

config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

from module_admin.service.external_hours_lookup_service import (
    EXTERNAL_HOURS_QUERY_TIMEOUT_MS,
    ExternalHoursLookupService,
)
from module_admin.dao.part_dao import PartDao
from module_admin.service.part_service import PartService
from module_admin.service.program_sheet_check_service import ProgramSheetCheckService, ProgramSheetWorkbookSummary


class _FakeDb:
    def __init__(self):
        self.commit_count = 0

    async def commit(self):
        self.commit_count += 1


class PartServiceImportContextTestCase(unittest.IsolatedAsyncioTestCase):
    def test_external_hours_lookup_sets_statement_timeout(self):
        class _FakeCursor:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def execute(self, *_args, **_kwargs):
                return None

            def fetchone(self):
                return None

        class _FakeConnection:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def cursor(self, *_args, **_kwargs):
                return _FakeCursor()

        with patch("module_admin.service.external_hours_lookup_service.psycopg2.connect", return_value=_FakeConnection()) as connect:
            result = ExternalHoursLookupService._get_part_operation_hours_sync("M250238-P4", "PS-02")

        self.assertEqual(result.message, "not_found")
        self.assertEqual(
            connect.call_args.kwargs.get("options"),
            f"-c statement_timeout={EXTERNAL_HOURS_QUERY_TIMEOUT_MS}",
        )

    async def test_import_part_json_passes_prebuilt_program_indexes(self):
        fake_db = _FakeDb()
        payload = {
            'meta_data': {'processing': 'CNC粗->钻孔'},
            'batch_meta': {'volume_data': {'length_mm': 10, 'width_mm': 20, 'height_mm': 30}},
        }
        workbook_summary = ProgramSheetWorkbookSummary(file_name='DIE-07-M250238-P7.xlsx', file_path='demo.xlsx')
        process = types.SimpleNamespace(id=3, process_name='测试工艺')
        mold = types.SimpleNamespace(id=9, mold_no='M250238-P7')
        external_lookup_result = types.SimpleNamespace(
            part_name='测试零件',
            material=None,
            quantity=None,
            heat_treatment=None,
            weight_kg=None,
            calculated_weight_kg=None,
            hours_by_operation={},
        )
        created_part = types.SimpleNamespace(id=11)
        sheet_index = {'DIE07M250238P7': ['D:/demo/Engineering_Sheets/DIE-07-M250238-P7.xlsx']}
        nc_index = {'DIE07M250238P7': ['D:/demo/NC_Code/DIE-07-M250238-P7']}
        nc_lookup_cache = {'D:/demo/NC_Code/DIE-07-M250238-P7': {'AROUGH': 'D:/demo/NC_Code/DIE-07-M250238-P7/A_rough.nc'}}

        with (
            patch.object(PartService, '_parse_json_filename', return_value=('DIE-07', 'M250238-P7')),
            patch.object(PartService, '_resolve_mold_by_import_no', AsyncMock(return_value=mold)),
            patch.object(ExternalHoursLookupService, 'get_part_operation_hours', AsyncMock(return_value=external_lookup_result)),
            patch.object(ProgramSheetCheckService, 'get_workbook_summary', MagicMock(return_value=workbook_summary)) as get_workbook_summary,
            patch.object(PartService, '_get_or_create_process_by_json_route', AsyncMock(return_value=(process, False, []))),
            patch.object(PartDao, 'get_part_by_mold_and_part_no', AsyncMock(return_value=None)),
            patch.object(PartDao, 'add_part_dao', AsyncMock(return_value=created_part)),
            patch.object(PartService, 'validate_part_uniqueness', AsyncMock()),
            patch.object(PartService, 'refresh_part_nc_program_snapshot', AsyncMock()),
        ):
            await PartService.import_part_json_bytes_services(
                fake_db,
                filename='DIE-07-M250238-P7.json',
                contents=json.dumps(payload).encode('utf-8'),
                current_user_id=1,
                program_sheet_root='D:/demo/Engineering_Sheets',
                program_nc_root='D:/demo/NC_Code',
                program_sheet_lookup_index=sheet_index,
                program_nc_directory_index=nc_index,
                program_nc_program_lookup_cache=nc_lookup_cache,
            )

        workbook_part = get_workbook_summary.call_args.args[0]
        self.assertIs(workbook_part['program_sheet_lookup_index'], sheet_index)
        self.assertIs(workbook_part['program_nc_directory_index'], nc_index)
        self.assertIs(workbook_part['program_nc_program_lookup_cache'], nc_lookup_cache)
        self.assertEqual(fake_db.commit_count, 1)


if __name__ == '__main__':
    unittest.main()
