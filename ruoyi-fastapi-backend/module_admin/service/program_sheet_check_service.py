from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from config.env import ProgramSheetConfig
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel


@dataclass
class ProgramSheetWorkbookSummary:
    file_name: str | None
    file_path: str | None
    face_types: dict[str, set[str]]
    source: str
    message: str | None = None


class ProgramSheetCheckService:
    FACE_CODES = ('A', 'B', 'C', 'D', 'E', 'F')
    MACHINING_TYPE_RULES = (
        (
            (
                'cnc\u5f00\u7c97',
                '\u5f00\u7c97',
                'cnc\u7c97\u52a0\u5de5',
                '\u7c97\u52a0\u5de5',
                '\u7c97\u94e3',
            ),
            '\u7c97\u52a0\u5de5',
        ),
        (
            (
                'cnc\u534a\u7cbe',
                '\u534a\u7cbe',
                '\u534a\u7cbe\u52a0\u5de5',
                '\u534a\u7cbe\u94e3',
            ),
            '\u534a\u7cbe\u52a0\u5de5',
        ),
        (
            (
                'cnc\u7cbe',
                '\u7cbe\u52a0\u5de5',
                '\u7cbe\u94e3',
                '\u7cbe\u4fee',
            ),
            '\u7cbe\u52a0\u5de5',
        ),
        (('\u94bb\u5b54', '\u6253\u5b54'), '\u94bb\u5b54'),
        (('\u653b\u7259', '\u653b\u4e1d'), '\u653b\u4e1d'),
    )
    MACHINING_TYPE_HEADER = '\u52a0\u5de5\u7c7b\u578b'
    FACE_PATTERN = re.compile(r'([A-F])\s*\u9762', re.IGNORECASE)

    @classmethod
    def enrich_operations(
        cls,
        part: Any,
        operations: list[ProcessOperationModel],
    ) -> list[ProcessOperationModel]:
        workbook_summary = cls._load_workbook_summary(part)
        return [cls._enrich_operation(operation, workbook_summary) for operation in operations]

    @classmethod
    def _enrich_operation(
        cls,
        operation: ProcessOperationModel,
        workbook_summary: ProgramSheetWorkbookSummary,
    ) -> ProcessOperationModel:
        required_codes = cls._get_required_codes(operation)
        matched_codes: list[str] = []
        missing_codes: list[str] = []
        expected_type = cls._infer_expected_machining_type(operation.operation_name)
        type_mismatch_codes: list[str] = []

        should_check_program_sheet = (
            int(operation.requires_program_sheet or 0) == 1
            and (operation.program_sheet_type or '') == 'nc_program'
            and (operation.program_check_mode or 'by_requirement') == 'by_requirement'
        )

        if should_check_program_sheet:
            for code in required_codes:
                available_types = workbook_summary.face_types.get(code)
                if available_types is None:
                    missing_codes.append(code)
                    continue
                if expected_type and expected_type not in available_types:
                    missing_codes.append(code)
                    type_mismatch_codes.append(code)
                    continue
                matched_codes.append(code)

        operation_status = 'missing_program' if should_check_program_sheet and missing_codes else 'pending'

        return operation.model_copy(
            update={
                'matched_requirement_codes': matched_codes,
                'missing_requirement_codes': missing_codes,
                'program_sheet_file_name': workbook_summary.file_name,
                'program_sheet_check_message': cls._build_check_message(
                    workbook_summary=workbook_summary,
                    expected_type=expected_type,
                    required_codes=required_codes,
                    matched_codes=matched_codes,
                    missing_codes=missing_codes,
                    type_mismatch_codes=type_mismatch_codes,
                ),
                'operation_status': operation_status,
            }
        )

    @classmethod
    def _build_check_message(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary,
        expected_type: str | None,
        required_codes: list[str],
        matched_codes: list[str],
        missing_codes: list[str],
        type_mismatch_codes: list[str],
    ) -> str | None:
        if not required_codes:
            return None
        if workbook_summary.file_name is None:
            return workbook_summary.message or '\u672a\u627e\u5230\u7a0b\u5e8f\u5355\u6587\u4ef6'
        if not missing_codes:
            if expected_type:
                return (
                    f'\u5df2\u5339\u914d\u7a0b\u5e8f\u5355 {workbook_summary.file_name}'
                    f'\uff0c\u52a0\u5de5\u7c7b\u578b\uff1a{expected_type}'
                )
            return f'\u5df2\u5339\u914d\u7a0b\u5e8f\u5355 {workbook_summary.file_name}'

        missing_text = ','.join(missing_codes)
        matched_text = ','.join(matched_codes)
        type_mismatch_text = ','.join(type_mismatch_codes)

        if type_mismatch_codes and expected_type:
            if matched_codes:
                return (
                    f'\u7a0b\u5e8f\u5355\u90e8\u5206\u5339\u914d\uff1a'
                    f'\u5df2\u5339\u914d({matched_text})\uff0c'
                    f'\u7f3a\u5931({missing_text})\uff0c'
                    f'\u5176\u4e2d {type_mismatch_text} '
                    f'\u672a\u5339\u914d\u5230[{expected_type}]'
                )
            return (
                f'\u7a0b\u5e8f\u5355\u7c7b\u578b\u4e0d\u5339\u914d\uff1a'
                f'\u7f3a\u5931({missing_text})\uff0c'
                f'\u672a\u5339\u914d\u5230[{expected_type}]'
            )

        if matched_codes:
            return (
                f'\u7a0b\u5e8f\u5355\u90e8\u5206\u5339\u914d\uff1a'
                f'\u5df2\u5339\u914d({matched_text})\uff0c'
                f'\u7f3a\u5931({missing_text})'
            )
        return f'\u7a0b\u5e8f\u5355\u7f3a\u5931\uff1a{missing_text}'

    @classmethod
    def _load_workbook_summary(cls, part: Any) -> ProgramSheetWorkbookSummary:
        storage = str(getattr(ProgramSheetConfig, 'program_sheet_storage', 'local') or 'local').strip().lower()
        if storage != 'local':
            return ProgramSheetWorkbookSummary(
                file_name=None,
                file_path=None,
                face_types={},
                source=storage,
                message='\u5f53\u524d\u7a0b\u5e8f\u5355\u5b58\u50a8\u6e90\u6682\u672a\u5b9e\u73b0\u6821\u9a8c',
            )

        local_root = cls._resolve_local_root()
        if local_root is None or not local_root.exists():
            return ProgramSheetWorkbookSummary(
                file_name=None,
                file_path=None,
                face_types={},
                source='local',
                message='\u7a0b\u5e8f\u5355\u76ee\u5f55\u4e0d\u5b58\u5728',
            )

        workbook_path = cls._resolve_workbook_path(local_root, part)
        if workbook_path is None:
            return ProgramSheetWorkbookSummary(
                file_name=None,
                file_path=None,
                face_types={},
                source='local',
                message='\u672a\u627e\u5230\u5bf9\u5e94\u7684\u7a0b\u5e8f\u5355\u6587\u4ef6',
            )

        face_types: dict[str, set[str]] = {}
        workbook = load_workbook(workbook_path, data_only=True, read_only=True)
        try:
            for sheet in workbook.worksheets:
                face_code = cls._extract_face_code(sheet.title)
                if face_code is None:
                    face_code = cls._extract_face_code(sheet.cell(row=1, column=1).value)
                if face_code is None:
                    continue
                face_types[face_code] = cls._extract_sheet_machining_types(sheet)
        finally:
            workbook.close()

        return ProgramSheetWorkbookSummary(
            file_name=workbook_path.name,
            file_path=str(workbook_path),
            face_types=face_types,
            source='local',
            message=None,
        )

    @classmethod
    def _resolve_local_root(cls) -> Path | None:
        raw_root = str(getattr(ProgramSheetConfig, 'program_sheet_local_root', '') or '').strip()
        if not raw_root:
            return None
        backend_root = Path(__file__).resolve().parents[2]
        local_root = Path(raw_root).expanduser()
        if not local_root.is_absolute():
            local_root = backend_root / local_root
        return local_root.resolve()

    @classmethod
    def _resolve_workbook_path(cls, local_root: Path, part: Any) -> Path | None:
        candidate_keys = cls._build_workbook_candidate_keys(part)
        if not candidate_keys:
            return None

        workbook_files = [
            path
            for pattern in ('*.xlsx', '*.xlsm')
            for path in local_root.rglob(pattern)
            if path.is_file()
        ]
        exact_matches: dict[str, list[Path]] = {}
        contains_matches: dict[str, list[Path]] = {}

        for workbook_path in workbook_files:
            normalized_stem = cls._normalize_key(workbook_path.stem)
            if not normalized_stem:
                continue
            for key in candidate_keys:
                if normalized_stem == key:
                    exact_matches.setdefault(key, []).append(workbook_path)
                elif key in normalized_stem:
                    contains_matches.setdefault(key, []).append(workbook_path)

        for key in candidate_keys:
            matched_files = exact_matches.get(key) or []
            if matched_files:
                return sorted(matched_files, key=lambda item: (len(item.stem), str(item)))[0]

        for key in candidate_keys:
            matched_files = contains_matches.get(key) or []
            if matched_files:
                return sorted(matched_files, key=lambda item: (len(item.stem), str(item)))[0]

        return None

    @classmethod
    def _build_workbook_candidate_keys(cls, part: Any) -> list[str]:
        part_no = cls._normalize_key(cls._read_attr(part, 'part_no', 'partNo'))
        mold_no = cls._normalize_key(cls._read_attr(part, 'mold_no', 'moldNo'))
        part_name = cls._normalize_key(cls._read_attr(part, 'part_name', 'partName'))

        candidates: list[str] = []
        for left, right in (
            (part_no, mold_no),
            (mold_no, part_no),
            (part_name, mold_no),
            (mold_no, part_name),
            (part_no, None),
            (part_name, None),
        ):
            if not left:
                continue
            candidate = f'{left}{right or ""}'
            if candidate and candidate not in candidates:
                candidates.append(candidate)
        return candidates

    @classmethod
    def _get_required_codes(cls, operation: ProcessOperationModel) -> list[str]:
        normalized_codes: list[str] = []
        for face in operation.faces or []:
            if int(getattr(face, 'requires_program_sheet', 0) or 0) != 1:
                continue
            code = cls._normalize_requirement_code(
                getattr(face, 'program_requirement_code', None) or getattr(face, 'face_code', None)
            )
            if code and code not in normalized_codes:
                normalized_codes.append(code)
        return normalized_codes

    @classmethod
    def _extract_face_code(cls, value: Any) -> str | None:
        text = cls._clean_text(value).upper()
        matched = cls.FACE_PATTERN.search(text)
        if matched:
            return matched.group(1)
        if text in cls.FACE_CODES:
            return text
        return None

    @classmethod
    def _extract_sheet_machining_types(cls, sheet) -> set[str]:
        header_row = None
        header_col = None
        max_scan_row = min(sheet.max_row or 0, 40)
        for row_index, row in enumerate(sheet.iter_rows(min_row=1, max_row=max_scan_row), start=1):
            for col_index, cell in enumerate(row, start=1):
                if cls._clean_text(cell.value) == cls.MACHINING_TYPE_HEADER:
                    header_row = row_index
                    header_col = col_index
                    break
            if header_row is not None:
                break

        if header_row is None or header_col is None:
            return set()

        machining_types: set[str] = set()
        blank_count = 0
        for row in sheet.iter_rows(min_row=header_row + 1, max_row=sheet.max_row):
            value = cls._normalize_machining_type(row[header_col - 1].value)
            if value:
                machining_types.add(value)
                blank_count = 0
                continue
            blank_count += 1
            if blank_count >= 10 and machining_types:
                break
        return machining_types

    @classmethod
    def _infer_expected_machining_type(cls, operation_name: str | None) -> str | None:
        text = cls._normalize_matching_text(operation_name)
        if not text:
            return None
        for keywords, target in cls.MACHINING_TYPE_RULES:
            if any(keyword in text for keyword in keywords):
                return target
        return None

    @classmethod
    def _normalize_machining_type(cls, value: Any) -> str | None:
        text = cls._normalize_matching_text(value)
        if not text:
            return None
        for keywords, target in cls.MACHINING_TYPE_RULES:
            if any(keyword in text for keyword in keywords):
                return target
        return cls._clean_text(value)

    @classmethod
    def _normalize_matching_text(cls, value: Any) -> str:
        text = cls._clean_text(value).lower()
        if not text:
            return ''
        return re.sub(r'\s+', '', text)

    @staticmethod
    def _normalize_requirement_code(value: Any) -> str | None:
        text = str(value or '').strip().upper()
        return text if text in ProgramSheetCheckService.FACE_CODES else None

    @staticmethod
    def _normalize_key(value: Any) -> str:
        text = str(value or '').strip().upper()
        return re.sub(r'[^0-9A-Z\u4E00-\u9FFF]+', '', text)

    @staticmethod
    def _clean_text(value: Any) -> str:
        return str(value or '').strip()

    @staticmethod
    def _read_attr(source: Any, *names: str) -> Any:
        if source is None:
            return None
        for name in names:
            if isinstance(source, dict) and name in source:
                return source.get(name)
            if hasattr(source, name):
                return getattr(source, name)
        return None
