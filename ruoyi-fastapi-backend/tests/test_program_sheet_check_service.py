import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from config.env import ProgramSheetConfig
from module_admin.entity.vo.process_operation_face_vo import ProcessOperationFaceModel
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.service.program_sheet_check_service import ProgramSheetCheckService, ProgramSheetWorkbookSummary


class ProgramSheetCheckServiceTestCase(unittest.TestCase):
    def test_face_hours_adds_tool_change_hours(self):
        original_tool_change_hours = ProgramSheetConfig.program_reserve_tool_change_hours
        original_nc_hour_factor = ProgramSheetConfig.program_nc_hour_factor
        ProgramSheetConfig.program_reserve_tool_change_hours = 0.05
        ProgramSheetConfig.program_nc_hour_factor = 1.2
        try:
            workbook_summary = ProgramSheetWorkbookSummary(
                file_name='demo.xlsx',
                file_path='demo.xlsx',
                face_hours={'A': {'钻孔': Decimal('0.0643333333')}},
                face_duration_minutes={'A': {'钻孔': [Decimal('0.35'), Decimal('1.99'), Decimal('0.81'), Decimal('0.71')]}},
            )
            operation = ProcessOperationModel(
                operation_name='钻孔',
                hours=Decimal('0'),
                faces=[
                    ProcessOperationFaceModel(
                        face_code='A',
                        face_name='A面',
                        plan_hours=Decimal('0'),
                        requires_program_sheet=1,
                        program_requirement_code='A',
                    )
                ],
            )

            enriched_operation = ProgramSheetCheckService._enrich_operation(operation, workbook_summary)
            face = enriched_operation.faces[0]

            self.assertEqual(face.base_plan_hours, Decimal('0.2643333333'))
            self.assertEqual(face.plan_hours, Decimal('0.31719999996'))
            self.assertEqual(enriched_operation.base_hours, Decimal('0.2643333333'))
            self.assertEqual(enriched_operation.hours, Decimal('0.31719999996'))
            self.assertEqual(face.plan_hours_formula, '((0.35+1.99+0.81+0.71)/60+0.05x4)x1.2=0.317')
        finally:
            ProgramSheetConfig.program_reserve_tool_change_hours = original_tool_change_hours
            ProgramSheetConfig.program_nc_hour_factor = original_nc_hour_factor

    def test_get_workbook_summary_uses_prebuilt_indexes_without_scanning_roots(self):
        temp_root = BACKEND_ROOT / 'tests' / '.tmp_program_sheet_check'
        sheet_root = temp_root / '07_Output' / 'Engineering_Sheets'
        nc_root = temp_root / '07_Output' / 'NC_Code'
        nc_directory = nc_root / 'DIE-07-M250238-P7'
        workbook_path = sheet_root / 'DIE-07-M250238-P7.xlsx'
        nc_file_path = nc_directory / 'A_rough.nc'

        if temp_root.exists():
            for path in sorted(temp_root.rglob('*'), reverse=True):
                if path.is_file():
                    path.unlink()
                elif path.is_dir():
                    path.rmdir()
            temp_root.rmdir()

        try:
            sheet_root.mkdir(parents=True, exist_ok=True)
            nc_directory.mkdir(parents=True, exist_ok=True)

            workbook = Workbook()
            worksheet = workbook.active
            worksheet.title = 'A面'
            worksheet['A1'] = 'A面'
            workbook.save(workbook_path)
            workbook.close()
            nc_file_path.write_text('G01 X1 Y1', encoding='utf-8')

            part = {
                'part_no': 'DIE-07',
                'mold_no': 'M250238-P7',
                'part_name': 'DIE-07',
                'program_sheet_root': str(sheet_root),
                'program_nc_root': str(nc_root),
                'program_sheet_lookup_index': {'DIE07M250238P7': [str(workbook_path.resolve())]},
                'program_nc_directory_index': {'DIE07M250238P7': [str(nc_directory.resolve())]},
                'program_nc_program_lookup_cache': {
                    str(nc_directory.resolve()): {'AROUGH': str(nc_file_path.resolve())}
                },
            }

            with patch.object(Path, 'rglob', side_effect=AssertionError('root scanning should be skipped')):
                summary = ProgramSheetCheckService.get_workbook_summary(part)

            self.assertEqual(summary.file_name, 'DIE-07-M250238-P7.xlsx')
            self.assertEqual(summary.nc_directory_path, str(nc_directory.resolve()))
            self.assertIn('AROUGH', summary.nc_program_lookup)
        finally:
            if temp_root.exists():
                for path in sorted(temp_root.rglob('*'), reverse=True):
                    if path.is_file():
                        path.unlink()
                    elif path.is_dir():
                        path.rmdir()
                temp_root.rmdir()

    def test_get_workbook_summary_reuses_cached_lookup_indexes_between_calls(self):
        temp_root = BACKEND_ROOT / 'tests' / '.tmp_program_sheet_cache'
        sheet_root = temp_root / '07_Output' / 'Engineering_Sheets'
        nc_root = temp_root / '07_Output' / 'NC_Code'
        nc_directory = nc_root / 'DIE-07-M250238-P7'
        workbook_path = sheet_root / 'DIE-07-M250238-P7.xlsx'
        nc_file_path = nc_directory / 'A_rough.nc'

        if temp_root.exists():
            for path in sorted(temp_root.rglob('*'), reverse=True):
                if path.is_file():
                    path.unlink()
                elif path.is_dir():
                    path.rmdir()
            temp_root.rmdir()

        original_rglob = Path.rglob
        call_counter = {'sheet_root': 0, 'nc_root': 0, 'nc_directory': 0}

        def counting_rglob(path_obj, pattern):
            resolved = str(path_obj.resolve())
            if resolved == str(sheet_root.resolve()) and pattern in ('*.xlsx', '*.xlsm'):
                call_counter['sheet_root'] += 1
            if resolved == str(nc_root.resolve()) and pattern == '*':
                call_counter['nc_root'] += 1
            if resolved == str(nc_directory.resolve()) and pattern == '*':
                call_counter['nc_directory'] += 1
            return original_rglob(path_obj, pattern)

        try:
            sheet_root.mkdir(parents=True, exist_ok=True)
            nc_directory.mkdir(parents=True, exist_ok=True)

            workbook = Workbook()
            worksheet = workbook.active
            worksheet.title = 'A面'
            worksheet['A1'] = 'A面'
            workbook.save(workbook_path)
            workbook.close()
            nc_file_path.write_text('G01 X1 Y1', encoding='utf-8')

            ProgramSheetCheckService.clear_lookup_caches()
            part = {
                'part_no': 'DIE-07',
                'mold_no': 'M250238-P7',
                'part_name': 'DIE-07',
                'program_sheet_root': str(sheet_root),
                'program_nc_root': str(nc_root),
            }

            with patch.object(Path, 'rglob', autospec=True, side_effect=counting_rglob):
                summary_first = ProgramSheetCheckService.get_workbook_summary(part)
                counters_after_first_call = dict(call_counter)
                summary_second = ProgramSheetCheckService.get_workbook_summary(part)

            self.assertEqual(summary_first.file_name, 'DIE-07-M250238-P7.xlsx')
            self.assertEqual(summary_second.file_name, 'DIE-07-M250238-P7.xlsx')
            self.assertGreater(counters_after_first_call['sheet_root'], 0)
            self.assertGreater(counters_after_first_call['nc_root'], 0)
            self.assertGreater(counters_after_first_call['nc_directory'], 0)
            self.assertEqual(call_counter, counters_after_first_call)
        finally:
            ProgramSheetCheckService.clear_lookup_caches()
            if temp_root.exists():
                for path in sorted(temp_root.rglob('*'), reverse=True):
                    if path.is_file():
                        path.unlink()
                    elif path.is_dir():
                        path.rmdir()
                temp_root.rmdir()


if __name__ == '__main__':
    unittest.main()
