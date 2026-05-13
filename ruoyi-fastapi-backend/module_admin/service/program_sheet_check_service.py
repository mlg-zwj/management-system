from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from config.env import ProgramSheetConfig
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel


@dataclass
class ProgramSheetWorkbookSummary:
    file_name: str | None
    file_path: str | None
    face_types: dict[str, set[str]] = field(default_factory=dict)
    face_programs: dict[str, dict[str, set[str]]] = field(default_factory=dict)
    face_hours: dict[str, dict[str, Decimal]] = field(default_factory=dict)
    face_duration_minutes: dict[str, dict[str, list[Decimal]]] = field(default_factory=dict)
    source: str = 'local'
    message: str | None = None
    nc_root_path: str | None = None
    nc_directory_path: str | None = None
    nc_program_lookup: dict[str, str] = field(default_factory=dict)
    nc_message: str | None = None


class ProgramSheetCheckService:
    FACE_CODES = ('A', 'B', 'C', 'D', 'E', 'F')
    FILE_LOOKUP_INDEX_CACHE: dict[tuple[str, tuple[str, ...]], dict[str, list[str]]] = {}
    DIRECTORY_LOOKUP_INDEX_CACHE: dict[str, dict[str, list[str]]] = {}
    NC_PROGRAM_LOOKUP_CACHE: dict[str, dict[str, str]] = {}
    MACHINING_TYPE_RULES = (
        (
            (
                'cnc开粗',
                '开粗',
                'cnc粗加工',
                '粗加工',
                '粗铣',
            ),
            '粗加工',
        ),
        (
            (
                'cnc半精',
                '半精',
                '半精加工',
                '半精铣',
            ),
            '半精加工',
        ),
        (
            (
                'cnc精',
                '精加工',
                '精铣',
                '精修',
            ),
            '精加工',
        ),
        (('钻孔', '打孔', '开孔', '孔'), '钻孔'),
        (('攻牙', '攻丝'), '攻丝'),
    )
    MACHINING_TYPE_HEADER = '加工类型'
    DETAIL_TABLE_HEADERS = ('序号', '程序名称', '加工类型')
    DURATION_HEADER = '时间'
    FACE_PATTERN = re.compile(r'([A-F])\s*面', re.IGNORECASE)

    @classmethod
    def enrich_operations(
        cls,
        part: Any,
        operations: list[ProcessOperationModel],
    ) -> list[ProcessOperationModel]:
        workbook_summary = cls.get_workbook_summary(part)
        return [cls._enrich_operation(operation, workbook_summary) for operation in operations]

    @classmethod
    def get_workbook_summary(cls, part: Any) -> ProgramSheetWorkbookSummary:
        return cls._load_workbook_summary(part)

    @classmethod
    def infer_expected_machining_type(cls, operation_name: str | None) -> str | None:
        return cls._infer_expected_machining_type(operation_name)

    @classmethod
    def clear_lookup_caches(cls) -> None:
        cls.FILE_LOOKUP_INDEX_CACHE.clear()
        cls.DIRECTORY_LOOKUP_INDEX_CACHE.clear()
        cls.NC_PROGRAM_LOOKUP_CACHE.clear()

    @classmethod
    def _enrich_operation(
        cls,
        operation: ProcessOperationModel,
        workbook_summary: ProgramSheetWorkbookSummary,
    ) -> ProcessOperationModel:
        required_codes = cls._get_required_codes(operation)
        matched_codes: list[str] = []
        matched_program_names_by_code: dict[str, list[str]] = {}
        missing_codes: list[str] = []
        expected_type = cls._infer_expected_machining_type(operation.operation_name)
        type_mismatch_codes: list[str] = []
        missing_program_name_codes: list[str] = []
        missing_nc_by_code: dict[str, list[str]] = {}
        should_check_program_sheet = (
            int(operation.requires_program_sheet or 0) == 1
            and (operation.program_sheet_type or '') == 'nc_program'
            and (operation.program_check_mode or 'by_requirement') == 'by_requirement'
        ) or (
            any(int(getattr(face, 'requires_program_sheet', 0) or 0) == 1 for face in (operation.faces or []))
            and (operation.program_sheet_type in (None, '', 'nc_program'))
        )
        if should_check_program_sheet:
            enriched_faces, formula_face_hours = cls._enrich_operation_faces(operation, workbook_summary, expected_type)
            resolved_operation_hours = cls._resolve_operation_hours(operation, enriched_faces)
            resolved_operation_base_hours = cls._resolve_operation_base_hours(operation, enriched_faces)
            operation_hour_factor = cls.get_nc_hour_factor() if enriched_faces else None
            operation_hours_formula = cls._build_operation_hours_formula(enriched_faces, formula_face_hours)
        else:
            enriched_faces, resolved_operation_hours = cls._apply_non_nc_hour_factor_to_faces(operation)
            resolved_operation_base_hours = cls._resolve_operation_base_hours(operation, enriched_faces)
            operation_hour_factor = cls.get_non_nc_hour_factor()
            operation_hours_formula = cls._build_non_nc_operation_hours_formula(operation, enriched_faces)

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

                program_names = cls._get_face_program_names(workbook_summary, code, expected_type)
                if not program_names:
                    missing_codes.append(code)
                    missing_program_name_codes.append(code)
                    continue

                missing_programs = cls._find_missing_nc_programs(workbook_summary, program_names)
                if missing_programs:
                    missing_codes.append(code)
                    missing_nc_by_code[code] = missing_programs
                    continue

                matched_codes.append(code)
                matched_program_names_by_code[code] = sorted(set(program_names))

        operation_status = 'missing_program' if should_check_program_sheet and missing_codes else 'pending'
        missing_program_names = sorted(
            {
                program_name
                for program_names in missing_nc_by_code.values()
                for program_name in program_names
            }
        )

        return operation.model_copy(
            update={
                'matched_requirement_codes': matched_codes,
                'matched_program_names_by_code': matched_program_names_by_code,
                'missing_requirement_codes': missing_codes,
                'missing_program_names': missing_program_names,
                'missing_program_names_by_code': missing_nc_by_code,
                'program_sheet_file_name': workbook_summary.file_name,
                'program_sheet_check_message': cls._build_check_message(
                    workbook_summary=workbook_summary,
                    expected_type=expected_type,
                    required_codes=required_codes,
                    matched_codes=matched_codes,
                    missing_codes=missing_codes,
                    type_mismatch_codes=type_mismatch_codes,
                    missing_program_name_codes=missing_program_name_codes,
                    missing_nc_by_code=missing_nc_by_code,
                ),
                'operation_status': operation_status,
                'base_hours': resolved_operation_base_hours,
                'hour_factor': operation_hour_factor,
                'hours': resolved_operation_hours,
                'faces': enriched_faces,
                'hours_formula': operation_hours_formula,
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
        missing_program_name_codes: list[str],
        missing_nc_by_code: dict[str, list[str]],
    ) -> str | None:
        if not required_codes:
            return None
        if workbook_summary.file_name is None:
            return workbook_summary.message or '未找到程序单文件'

        base_text = f'已匹配程序单 {workbook_summary.file_name}'
        if expected_type:
            base_text = f'{base_text}，加工类型：{expected_type}'

        if not missing_codes:
            return f'{base_text}，NC程序齐全'

        issues: list[str] = []
        if type_mismatch_codes and expected_type:
            issues.append(f'{",".join(type_mismatch_codes)} 未匹配到[{expected_type}]')
        if missing_program_name_codes:
            issues.append(f'{",".join(missing_program_name_codes)} 未提取到程序名称')
        if missing_nc_by_code:
            if workbook_summary.nc_message and not workbook_summary.nc_directory_path:
                issues.append(workbook_summary.nc_message)
            else:
                issues.append(f'缺少NC程序：{cls._format_missing_nc_by_code(missing_nc_by_code)}')
        elif workbook_summary.nc_message:
            issues.append(workbook_summary.nc_message)

        missing_text = ','.join(missing_codes)
        matched_text = ','.join(matched_codes)
        issue_text = '；'.join(issue for issue in issues if issue)

        if matched_codes:
            if issue_text:
                return f'{base_text}，部分匹配：已匹配({matched_text})，缺失({missing_text})，{issue_text}'
            return f'{base_text}，部分匹配：已匹配({matched_text})，缺失({missing_text})'

        if issue_text:
            return f'{base_text}，校验失败：缺失({missing_text})，{issue_text}'
        return f'{base_text}，校验失败：缺失({missing_text})'

    @classmethod
    def _load_workbook_summary(cls, part: Any) -> ProgramSheetWorkbookSummary:
        storage = str(getattr(ProgramSheetConfig, 'program_sheet_storage', 'local') or 'local').strip().lower()
        if storage != 'local':
            return ProgramSheetWorkbookSummary(
                file_name=None,
                file_path=None,
                source=storage,
                message='当前程序单存储源暂未实现校验',
            )

        local_roots = cls._resolve_search_roots(
            part,
            default_field_name='program_sheet_local_root',
            override_names=('program_sheet_local_root_override', 'program_sheet_root'),
        )
        workbook_lookup_index = cls._read_attr(part, 'program_sheet_lookup_index')
        if not local_roots:
            return ProgramSheetWorkbookSummary(
                file_name=None,
                file_path=None,
                source='local',
                message='程序单目录不存在',
            )

        workbook_path: Path | None = None
        for local_root in local_roots:
            if local_root is None or not local_root.exists():
                continue
            current_lookup_index = workbook_lookup_index or cls.get_cached_file_lookup_index(
                local_root,
                '*.xlsx',
                '*.xlsm',
            )
            workbook_path = cls._resolve_workbook_path(local_root, part, lookup_index=current_lookup_index)
            if workbook_path is not None:
                break
        if workbook_path is None:
            return ProgramSheetWorkbookSummary(
                file_name=None,
                file_path=None,
                source='local',
                message='未找到对应的程序单文件',
            )

        face_types: dict[str, set[str]] = {}
        face_programs: dict[str, dict[str, set[str]]] = {}
        face_hours: dict[str, dict[str, Decimal]] = {}
        face_duration_minutes: dict[str, dict[str, list[Decimal]]] = {}
        workbook = load_workbook(workbook_path, data_only=True, read_only=True)
        try:
            for sheet in workbook.worksheets:
                face_code = cls._extract_face_code(sheet.title)
                if face_code is None:
                    face_code = cls._extract_face_code(sheet.cell(row=1, column=1).value)
                if face_code is None:
                    continue
                machining_types, programs_by_type, hours_by_type, duration_minutes_by_type = cls._extract_sheet_detail_data(sheet)
                face_types[face_code] = machining_types
                face_programs[face_code] = programs_by_type
                face_hours[face_code] = hours_by_type
                face_duration_minutes[face_code] = duration_minutes_by_type
        finally:
            workbook.close()

        nc_roots = cls._resolve_search_roots(
            part,
            default_field_name='program_nc_local_root',
            override_names=('program_nc_local_root_override', 'program_nc_root'),
        )
        nc_directory_lookup_index = cls._read_attr(part, 'program_nc_directory_index')
        nc_program_lookup_cache = cls._read_attr(part, 'program_nc_program_lookup_cache')
        nc_root_path = str(nc_roots[0]) if nc_roots else None
        nc_directory_path: str | None = None
        nc_program_lookup: dict[str, str] = {}
        nc_message: str | None = None

        if not nc_roots:
            nc_message = '未配置NC程序目录'
        else:
            matched_nc_root: Path | None = None
            for nc_root in nc_roots:
                if nc_root is None or not nc_root.exists():
                    continue
                current_directory_lookup_index = nc_directory_lookup_index or cls.get_cached_directory_lookup_index(
                    nc_root
                )
                current_program_lookup_cache = nc_program_lookup_cache or cls.NC_PROGRAM_LOOKUP_CACHE
                nc_directory = cls._resolve_nc_directory(
                    nc_root,
                    workbook_path,
                    part,
                    lookup_index=current_directory_lookup_index,
                )
                if nc_directory is None:
                    continue
                matched_nc_root = nc_root
                nc_directory_path = str(nc_directory)
                nc_program_lookup = cls._resolve_nc_program_lookup(nc_directory, current_program_lookup_cache)
                if not nc_program_lookup:
                    nc_message = f'NC目录[{nc_directory.name}]下未找到.nc程序'
                break
            if matched_nc_root is None and not nc_message:
                nc_message = f'未找到零件[{workbook_path.stem}]对应的NC程序目录'

        return ProgramSheetWorkbookSummary(
            file_name=workbook_path.name,
            file_path=str(workbook_path),
            face_types=face_types,
            face_programs=face_programs,
            face_hours=face_hours,
            face_duration_minutes=face_duration_minutes,
            source='local',
            message=None,
            nc_root_path=nc_root_path,
            nc_directory_path=nc_directory_path,
            nc_program_lookup=nc_program_lookup,
            nc_message=nc_message,
        )

    @classmethod
    def build_file_lookup_index(cls, root: Any, *patterns: str) -> dict[str, list[str]]:
        resolved_root = cls._resolve_runtime_root(root)
        if resolved_root is None or not resolved_root.exists() or not resolved_root.is_dir():
            return {}
        normalized_patterns = tuple(pattern for pattern in patterns if pattern) or ('*',)
        index: dict[str, list[str]] = {}
        for pattern in normalized_patterns:
            for path in resolved_root.rglob(pattern):
                if not path.is_file():
                    continue
                normalized_key = cls._normalize_key(path.stem)
                if not normalized_key:
                    continue
                index.setdefault(normalized_key, []).append(str(path.resolve()))
        return cls._sort_lookup_index(index)

    @classmethod
    def get_cached_file_lookup_index(cls, root: Any, *patterns: str) -> dict[str, list[str]]:
        resolved_root = cls._resolve_runtime_root(root)
        if resolved_root is None or not resolved_root.exists() or not resolved_root.is_dir():
            return {}
        normalized_patterns = tuple(pattern for pattern in patterns if pattern) or ('*',)
        cache_key = (str(resolved_root), normalized_patterns)
        cached_index = cls.FILE_LOOKUP_INDEX_CACHE.get(cache_key)
        if cached_index is not None:
            return cached_index
        built_index = cls.build_file_lookup_index(resolved_root, *normalized_patterns)
        cls.FILE_LOOKUP_INDEX_CACHE[cache_key] = built_index
        return built_index

    @classmethod
    def build_directory_lookup_index(cls, root: Any) -> dict[str, list[str]]:
        resolved_root = cls._resolve_runtime_root(root)
        if resolved_root is None or not resolved_root.exists() or not resolved_root.is_dir():
            return {}
        index: dict[str, list[str]] = {}
        for path in resolved_root.rglob('*'):
            if not path.is_dir():
                continue
            normalized_key = cls._normalize_key(path.name)
            if not normalized_key:
                continue
            index.setdefault(normalized_key, []).append(str(path.resolve()))
        return cls._sort_lookup_index(index)

    @classmethod
    def get_cached_directory_lookup_index(cls, root: Any) -> dict[str, list[str]]:
        resolved_root = cls._resolve_runtime_root(root)
        if resolved_root is None or not resolved_root.exists() or not resolved_root.is_dir():
            return {}
        cache_key = str(resolved_root)
        cached_index = cls.DIRECTORY_LOOKUP_INDEX_CACHE.get(cache_key)
        if cached_index is not None:
            return cached_index
        built_index = cls.build_directory_lookup_index(resolved_root)
        cls.DIRECTORY_LOOKUP_INDEX_CACHE[cache_key] = built_index
        return built_index

    @classmethod
    def _sort_lookup_index(cls, index: dict[str, list[str]]) -> dict[str, list[str]]:
        sorted_index: dict[str, list[str]] = {}
        for key, paths in index.items():
            normalized_paths = {str(Path(path).resolve()) for path in paths or [] if path}
            sorted_index[key] = sorted(
                normalized_paths,
                key=lambda item: (len(Path(item).stem or Path(item).name), item),
            )
        return sorted_index

    @classmethod
    def _resolve_config_root(cls, field_name: str) -> Path | None:
        raw_root = str(getattr(ProgramSheetConfig, field_name, '') or '').strip()
        if not raw_root:
            return None
        backend_root = Path(__file__).resolve().parents[2]
        target_root = Path(raw_root).expanduser()
        if not target_root.is_absolute():
            target_root = backend_root / target_root
        return target_root.resolve()

    @classmethod
    def _resolve_search_roots(
        cls,
        part: Any,
        *,
        default_field_name: str,
        override_names: tuple[str, ...] = (),
    ) -> list[Path]:
        roots: list[Path] = []
        for override_name in override_names:
            override_value = cls._read_attr(part, override_name)
            override_root = cls._resolve_runtime_root(override_value)
            if override_root and override_root not in roots:
                roots.append(override_root)

        default_root = cls._resolve_config_root(default_field_name)
        if default_root and default_root not in roots:
            roots.append(default_root)

        fallback_output_root = cls._resolve_runtime_root('../output')
        if fallback_output_root and fallback_output_root not in roots:
            roots.append(fallback_output_root)
        return roots

    @classmethod
    def _resolve_runtime_root(cls, raw_root: Any) -> Path | None:
        raw_text = str(raw_root or '').strip()
        if not raw_text:
            return None
        backend_root = Path(__file__).resolve().parents[2]
        target_root = Path(raw_text).expanduser()
        if not target_root.is_absolute():
            target_root = backend_root / target_root
        return target_root.resolve()

    @classmethod
    def _resolve_workbook_path(
        cls,
        local_root: Path,
        part: Any,
        *,
        lookup_index: dict[str, list[str]] | None = None,
    ) -> Path | None:
        candidate_keys = cls._build_workbook_candidate_keys(part)
        if not candidate_keys:
            return None

        indexed_match = cls._resolve_candidate_path_from_index(candidate_keys, lookup_index)
        if indexed_match is not None:
            return indexed_match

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
    def _resolve_nc_directory(
        cls,
        nc_root: Path,
        workbook_path: Path,
        part: Any,
        *,
        lookup_index: dict[str, list[str]] | None = None,
    ) -> Path | None:
        candidate_keys = [cls._normalize_key(workbook_path.stem), *cls._build_workbook_candidate_keys(part)]
        normalized_keys: list[str] = []
        for key in candidate_keys:
            if key and key not in normalized_keys:
                normalized_keys.append(key)
        if not normalized_keys:
            return None

        indexed_match = cls._resolve_candidate_path_from_index(normalized_keys, lookup_index)
        if indexed_match is not None:
            return indexed_match

        nc_directories = [path for path in nc_root.rglob('*') if path.is_dir()]
        exact_matches: dict[str, list[Path]] = {}
        contains_matches: dict[str, list[Path]] = {}

        for directory_path in nc_directories:
            normalized_name = cls._normalize_key(directory_path.name)
            if not normalized_name:
                continue
            for key in normalized_keys:
                if normalized_name == key:
                    exact_matches.setdefault(key, []).append(directory_path)
                elif key in normalized_name:
                    contains_matches.setdefault(key, []).append(directory_path)

        for key in normalized_keys:
            matched_directories = exact_matches.get(key) or []
            if matched_directories:
                return sorted(matched_directories, key=lambda item: (len(item.name), str(item)))[0]

        for key in normalized_keys:
            matched_directories = contains_matches.get(key) or []
            if matched_directories:
                return sorted(matched_directories, key=lambda item: (len(item.name), str(item)))[0]

        return None

    @classmethod
    def _resolve_candidate_path_from_index(
        cls,
        candidate_keys: list[str],
        lookup_index: dict[str, list[str]] | None,
    ) -> Path | None:
        if not candidate_keys or not lookup_index:
            return None

        exact_matches: dict[str, list[Path]] = {}
        contains_matches: dict[str, list[Path]] = {}
        for normalized_name, raw_paths in lookup_index.items():
            if not normalized_name:
                continue
            resolved_paths = [Path(path) for path in raw_paths or [] if path]
            if not resolved_paths:
                continue
            for key in candidate_keys:
                if normalized_name == key:
                    exact_matches.setdefault(key, []).extend(resolved_paths)
                elif key in normalized_name:
                    contains_matches.setdefault(key, []).extend(resolved_paths)

        for key in candidate_keys:
            matched_paths = exact_matches.get(key) or []
            if matched_paths:
                return sorted(matched_paths, key=lambda item: (len(item.stem or item.name), str(item)))[0]

        for key in candidate_keys:
            matched_paths = contains_matches.get(key) or []
            if matched_paths:
                return sorted(matched_paths, key=lambda item: (len(item.stem or item.name), str(item)))[0]

        return None

    @classmethod
    def _resolve_nc_program_lookup(
        cls,
        nc_directory: Path,
        lookup_cache: dict[str, dict[str, str]] | None,
    ) -> dict[str, str]:
        cache_key = str(nc_directory.resolve())
        if isinstance(lookup_cache, dict):
            cached_lookup = lookup_cache.get(cache_key)
            if isinstance(cached_lookup, dict):
                return cached_lookup

        nc_program_lookup = cls._build_nc_program_lookup(nc_directory)
        if isinstance(lookup_cache, dict):
            lookup_cache[cache_key] = nc_program_lookup
        return nc_program_lookup

    @classmethod
    def _build_nc_program_lookup(cls, nc_directory: Path) -> dict[str, str]:
        lookup: dict[str, str] = {}
        for path in nc_directory.rglob('*'):
            if not path.is_file() or path.suffix.lower() != '.nc':
                continue
            normalized_stem = cls._normalize_key(path.stem)
            if not normalized_stem:
                continue
            current_path = lookup.get(normalized_stem)
            resolved_path = str(path.resolve())
            if current_path is None or len(resolved_path) < len(current_path):
                lookup[normalized_stem] = resolved_path
        return lookup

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
    def _extract_sheet_detail_data(
        cls, sheet
    ) -> tuple[set[str], dict[str, set[str]], dict[str, Decimal], dict[str, list[Decimal]]]:
        header_row, header_mapping = cls._locate_detail_table_columns(sheet)
        if header_row is None or not header_mapping:
            fallback_row, fallback_col = cls._locate_generic_machining_type_header(sheet)
            if fallback_row is None or fallback_col is None:
                return set(), {}, {}, {}
            return cls._extract_machining_types_only(sheet, fallback_row, fallback_col), {}, {}, {}

        sequence_col = header_mapping.get('序号', 1)
        program_col = header_mapping.get('程序名称', 2)
        machining_type_col = header_mapping.get(cls.MACHINING_TYPE_HEADER)
        duration_col = header_mapping.get(cls.DURATION_HEADER)
        if machining_type_col is None:
            return set(), {}, {}

        machining_types: set[str] = set()
        programs_by_type: dict[str, set[str]] = {}
        hours_by_type: dict[str, Decimal] = {}
        duration_minutes_by_type: dict[str, list[Decimal]] = {}
        blank_count = 0

        for row in sheet.iter_rows(min_row=header_row + 1, max_row=sheet.max_row):
            sequence_value = cls._read_row_value(row, sequence_col)
            program_name = cls._read_row_value(row, program_col)
            raw_type = cls._read_row_value(row, machining_type_col)
            raw_duration = cls._read_row_value(row, duration_col) if duration_col else None
            normalized_type = cls._normalize_machining_type(raw_type)

            if normalized_type:
                machining_types.add(normalized_type)
                if program_name:
                    programs_by_type.setdefault(normalized_type, set()).add(program_name)
                duration_value = cls._parse_decimal(raw_duration)
                if duration_value is not None:
                    duration_hours = duration_value / Decimal('60')
                    hours_by_type[normalized_type] = (
                        hours_by_type.get(normalized_type, Decimal('0')) + duration_hours
                    )
                    duration_minutes_by_type.setdefault(normalized_type, []).append(duration_value)
                blank_count = 0
                continue

            if sequence_value or program_name or cls._clean_text(raw_type):
                blank_count = 0
                continue

            blank_count += 1
            if blank_count >= 10 and (machining_types or programs_by_type):
                break

        return machining_types, programs_by_type, hours_by_type, duration_minutes_by_type

    @classmethod
    def _extract_machining_types_only(cls, sheet, header_row: int, header_col: int) -> set[str]:
        machining_types: set[str] = set()
        blank_count = 0
        for row in sheet.iter_rows(min_row=header_row + 1, max_row=sheet.max_row):
            raw_type = cls._read_row_value(row, header_col)
            normalized_type = cls._normalize_machining_type(raw_type)
            if normalized_type:
                machining_types.add(normalized_type)
                blank_count = 0
                continue
            if cls._clean_text(raw_type):
                blank_count = 0
                continue
            blank_count += 1
            if blank_count >= 10 and machining_types:
                break
        return machining_types

    @classmethod
    def _locate_detail_table_columns(cls, sheet) -> tuple[int | None, dict[str, int]]:
        max_scan_row = min(sheet.max_row or 0, 80)
        for row_index, row in enumerate(sheet.iter_rows(min_row=1, max_row=max_scan_row), start=1):
            header_mapping: dict[str, int] = {}
            for col_index, cell in enumerate(row, start=1):
                value = cls._clean_text(cell.value)
                if value:
                    header_mapping[value] = col_index
            if not set(cls.DETAIL_TABLE_HEADERS).issubset(header_mapping):
                continue
            return row_index, header_mapping
        return None, {}

    @classmethod
    def _locate_generic_machining_type_header(cls, sheet) -> tuple[int | None, int | None]:
        max_scan_row = min(sheet.max_row or 0, 40)
        for row_index, row in enumerate(sheet.iter_rows(min_row=1, max_row=max_scan_row), start=1):
            for col_index, cell in enumerate(row, start=1):
                if cls._clean_text(cell.value) == cls.MACHINING_TYPE_HEADER:
                    return row_index, col_index
        return None, None

    @classmethod
    def _get_face_program_names(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary,
        face_code: str,
        expected_type: str | None,
    ) -> list[str]:
        face_program_map = workbook_summary.face_programs.get(face_code) or {}
        if expected_type:
            return sorted(face_program_map.get(expected_type) or set())

        merged_program_names: set[str] = set()
        for program_names in face_program_map.values():
            merged_program_names.update(program_names)
        return sorted(merged_program_names)

    @classmethod
    def _find_missing_nc_programs(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary,
        program_names: list[str],
    ) -> list[str]:
        missing_programs: list[str] = []
        for program_name in program_names:
            normalized_name = cls._normalize_key(program_name)
            if not normalized_name:
                missing_programs.append(program_name)
                continue
            if normalized_name not in workbook_summary.nc_program_lookup:
                missing_programs.append(program_name)
        return missing_programs

    @classmethod
    def _format_missing_nc_by_code(cls, missing_nc_by_code: dict[str, list[str]]) -> str:
        formatted_chunks: list[str] = []
        for face_code in sorted(missing_nc_by_code):
            missing_programs = missing_nc_by_code[face_code]
            preview = ','.join(missing_programs[:3])
            if len(missing_programs) > 3:
                preview = f'{preview} 等{len(missing_programs)}个'
            formatted_chunks.append(f'{face_code}({preview})')
        return '；'.join(formatted_chunks)

    @classmethod
    def get_face_type_hours(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary | None,
        face_code: str,
        machining_type: str | None,
    ) -> Decimal:
        if not workbook_summary or not machining_type:
            return Decimal('0')
        face_hour_map = workbook_summary.face_hours.get(face_code) or {}
        return face_hour_map.get(machining_type, Decimal('0'))

    @classmethod
    def get_face_type_duration_minutes(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary | None,
        face_code: str,
        machining_type: str | None,
    ) -> list[Decimal]:
        if not workbook_summary or not machining_type:
            return []
        face_duration_map = workbook_summary.face_duration_minutes.get(face_code) or {}
        return list(face_duration_map.get(machining_type) or [])

    @classmethod
    def get_face_type_adjusted_hours(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary | None,
        face_code: str,
        machining_type: str | None,
    ) -> Decimal:
        normal_hours = cls.get_face_type_normal_hours(workbook_summary, face_code, machining_type)
        if normal_hours <= 0:
            return normal_hours
        return cls.apply_hour_factor(normal_hours, cls.get_nc_hour_factor())

    @classmethod
    def get_face_type_normal_hours(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary | None,
        face_code: str,
        machining_type: str | None,
    ) -> Decimal:
        base_hours = cls.get_face_type_hours(workbook_summary, face_code, machining_type)
        if base_hours <= 0:
            return base_hours
        tool_change_count = cls.get_face_type_program_count(workbook_summary, face_code, machining_type)
        if tool_change_count <= 0:
            return base_hours
        return base_hours + cls.get_tool_change_hours() * Decimal(tool_change_count)

    @classmethod
    def get_face_type_program_count(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary | None,
        face_code: str,
        machining_type: str | None,
    ) -> int:
        if not workbook_summary or not machining_type:
            return 0
        face_duration_map = workbook_summary.face_duration_minutes.get(face_code) or {}
        return len(face_duration_map.get(machining_type) or [])

    @classmethod
    def get_tool_change_hours(cls) -> Decimal:
        return cls._get_decimal_config('program_reserve_tool_change_hours')

    @classmethod
    def get_nc_hour_factor(cls) -> Decimal:
        factor = cls._get_decimal_config('program_nc_hour_factor')
        return factor if factor > 0 else Decimal('1')

    @classmethod
    def get_non_nc_hour_factor(cls) -> Decimal:
        factor = cls._get_decimal_config('program_non_nc_hour_factor')
        return factor if factor > 0 else Decimal('1')

    @staticmethod
    def apply_hour_factor(hours: Decimal | None, factor: Decimal | None) -> Decimal | None:
        if hours is None:
            return None
        decimal_hours = hours if isinstance(hours, Decimal) else Decimal(str(hours))
        decimal_factor = factor if isinstance(factor, Decimal) else Decimal(str(factor or 1))
        return decimal_hours * decimal_factor

    @classmethod
    def get_machining_type_hour_factor(cls, machining_type: str | None) -> Decimal:
        return cls.get_nc_hour_factor() if machining_type else Decimal('1')

    @classmethod
    def _enrich_operation_faces(
        cls,
        operation: ProcessOperationModel,
        workbook_summary: ProgramSheetWorkbookSummary,
        expected_type: str | None,
    ) -> tuple[list[Any], list[Decimal]]:
        enriched_faces: list[Any] = []
        formula_face_hours: list[Decimal] = []
        for face in operation.faces or []:
            face_code = cls._normalize_requirement_code(
                getattr(face, 'program_requirement_code', None) or getattr(face, 'face_code', None)
            )
            resolved_type = cls._resolve_face_machining_type(
                workbook_summary=workbook_summary,
                face_code=face_code,
                expected_type=expected_type,
                result_hours=getattr(face, 'plan_hours', None),
            )
            normal_hours = (
                cls.get_face_type_normal_hours(workbook_summary, face_code, resolved_type)
                if face_code and resolved_type
                else None
            )
            exact_hours = cls.apply_hour_factor(normal_hours, cls.get_nc_hour_factor()) if normal_hours is not None else None
            face_formula = cls._build_face_hours_formula(
                workbook_summary=workbook_summary,
                face_code=face_code,
                machining_type=resolved_type,
                result_hours=exact_hours,
            )
            face_update_payload: dict[str, Any] = {
                'base_plan_hours': normal_hours,
                'hour_factor': cls.get_nc_hour_factor() if exact_hours is not None else None,
                'plan_hours_formula': face_formula,
            }
            if exact_hours is not None:
                face_update_payload['plan_hours'] = exact_hours
            enriched_faces.append(face.model_copy(update=face_update_payload))
            if exact_hours is not None and face_formula:
                formula_face_hours.append(exact_hours)
        return enriched_faces, formula_face_hours

    @classmethod
    def _resolve_operation_hours(
        cls,
        operation: ProcessOperationModel,
        faces: list[Any],
    ) -> Decimal | None:
        if not faces:
            return getattr(operation, 'hours', None)
        face_hours = [item.plan_hours for item in faces if getattr(item, 'plan_hours', None) is not None]
        if not face_hours:
            return getattr(operation, 'hours', None)
        total_hours = sum(face_hours, Decimal('0'))
        return total_hours

    @classmethod
    def _resolve_operation_base_hours(
        cls,
        operation: ProcessOperationModel,
        faces: list[Any],
    ) -> Decimal | None:
        if not faces:
            return getattr(operation, 'base_hours', None) or getattr(operation, 'hours', None)
        face_hours = [
            getattr(item, 'base_plan_hours', None)
            for item in faces
            if getattr(item, 'base_plan_hours', None) is not None
        ]
        if not face_hours:
            return getattr(operation, 'base_hours', None) or getattr(operation, 'hours', None)
        return sum(face_hours, Decimal('0'))

    @classmethod
    def _resolve_operation_input_base_hours(cls, operation: ProcessOperationModel) -> Decimal | None:
        base_hours = getattr(operation, 'base_hours', None)
        if base_hours is not None:
            return base_hours if isinstance(base_hours, Decimal) else Decimal(str(base_hours))

        hours = getattr(operation, 'hours', None)
        if hours is None:
            return None
        decimal_hours = hours if isinstance(hours, Decimal) else Decimal(str(hours))
        stored_factor = getattr(operation, 'hour_factor', None)
        decimal_factor = stored_factor if isinstance(stored_factor, Decimal) else Decimal(str(stored_factor or 0))
        if decimal_factor > 0 and decimal_factor != Decimal('1'):
            return decimal_hours / decimal_factor
        return decimal_hours

    @classmethod
    def _resolve_face_input_base_hours(cls, face: Any) -> Decimal | None:
        base_hours = getattr(face, 'base_plan_hours', None)
        if base_hours is not None:
            return base_hours if isinstance(base_hours, Decimal) else Decimal(str(base_hours))

        plan_hours = getattr(face, 'plan_hours', None)
        if plan_hours is None:
            return None
        decimal_hours = plan_hours if isinstance(plan_hours, Decimal) else Decimal(str(plan_hours))
        stored_factor = getattr(face, 'hour_factor', None)
        decimal_factor = stored_factor if isinstance(stored_factor, Decimal) else Decimal(str(stored_factor or 0))
        if decimal_factor > 0 and decimal_factor != Decimal('1'):
            return decimal_hours / decimal_factor
        return decimal_hours

    @classmethod
    def _apply_non_nc_hour_factor_to_faces(
        cls,
        operation: ProcessOperationModel,
    ) -> tuple[list[Any], Decimal | None]:
        factor = cls.get_non_nc_hour_factor()
        if operation.faces:
            enriched_faces: list[Any] = []
            adjusted_hours: list[Decimal] = []
            for face in operation.faces:
                base_hours = cls._resolve_face_input_base_hours(face)
                adjusted_hours_value = cls.apply_hour_factor(base_hours, factor) if base_hours is not None else None
                update_payload = {
                    'base_plan_hours': base_hours,
                    'hour_factor': factor,
                    'plan_hours': adjusted_hours_value,
                    'plan_hours_formula': cls._build_allowance_formula(base_hours, factor, adjusted_hours_value),
                }
                enriched_faces.append(face.model_copy(update=update_payload))
                if adjusted_hours_value is not None:
                    adjusted_hours.append(adjusted_hours_value)
            return enriched_faces, sum(adjusted_hours, Decimal('0')) if adjusted_hours else getattr(operation, 'hours', None)

        base_hours = cls._resolve_operation_input_base_hours(operation)
        adjusted_hours = cls.apply_hour_factor(base_hours, factor) if base_hours is not None else getattr(operation, 'hours', None)
        return [], adjusted_hours

    @classmethod
    def _build_non_nc_operation_hours_formula(
        cls,
        operation: ProcessOperationModel,
        faces: list[Any],
    ) -> str | None:
        factor = cls.get_non_nc_hour_factor()
        if faces:
            formulas = [
                getattr(face, 'plan_hours_formula', None)
                for face in faces
                if getattr(face, 'plan_hours_formula', None)
            ]
            if formulas:
                return '\n'.join(formulas)
        base_hours = cls._resolve_operation_input_base_hours(operation)
        adjusted_hours = cls.apply_hour_factor(base_hours, factor) if base_hours is not None else None
        return cls._build_allowance_formula(base_hours, factor, adjusted_hours)

    @classmethod
    def _build_allowance_formula(
        cls,
        base_hours: Decimal | None,
        factor: Decimal | None,
        result_hours: Decimal | None,
    ) -> str | None:
        if base_hours is None or result_hours is None:
            return None
        decimal_factor = factor if isinstance(factor, Decimal) else Decimal(str(factor or 1))
        if decimal_factor == Decimal('1'):
            return cls._format_decimal_text(result_hours, fixed_scale=3)
        return (
            f'{cls._format_decimal_text(base_hours, fixed_scale=3)}x'
            f'{cls._format_decimal_text(decimal_factor, max_scale=3)}='
            f'{cls._format_decimal_text(result_hours, fixed_scale=3)}'
        )

    @classmethod
    def _resolve_face_machining_type(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary,
        face_code: str | None,
        expected_type: str | None,
        result_hours: Decimal | None,
    ) -> str | None:
        if not face_code:
            return expected_type

        duration_map = workbook_summary.face_duration_minutes.get(face_code) or {}
        if expected_type and expected_type in duration_map:
            return expected_type

        if result_hours is None:
            return expected_type

        target_hours = result_hours if isinstance(result_hours, Decimal) else Decimal(str(result_hours))
        tolerance = Decimal('0.01')
        for machining_type in duration_map:
            calculated_hours = cls.get_face_type_adjusted_hours(workbook_summary, face_code, machining_type)
            normal_hours = cls.get_face_type_normal_hours(workbook_summary, face_code, machining_type)
            if abs(calculated_hours - target_hours) <= tolerance or abs(normal_hours - target_hours) <= tolerance:
                return machining_type

        return expected_type

    @classmethod
    def _build_face_hours_formula(
        cls,
        workbook_summary: ProgramSheetWorkbookSummary,
        face_code: str | None,
        machining_type: str | None,
        result_hours: Decimal | None,
    ) -> str | None:
        if not face_code or not machining_type:
            return None
        duration_minutes = cls.get_face_type_duration_minutes(workbook_summary, face_code, machining_type)
        if not duration_minutes:
            return None

        tool_change_hours = cls.get_tool_change_hours()
        tool_change_count = len(duration_minutes)
        factor = cls.get_nc_hour_factor()
        minute_expr = '+'.join(cls._format_decimal_text(item, max_scale=2) for item in duration_minutes)
        resolved_hours = result_hours
        if resolved_hours is None:
            resolved_hours = cls.get_face_type_adjusted_hours(workbook_summary, face_code, machining_type)
        if resolved_hours is None:
            return None

        result_text = cls._format_decimal_text(resolved_hours, fixed_scale=3)
        base_expr = f'({minute_expr})/60'
        normal_expr = base_expr
        if tool_change_hours > 0 and tool_change_count > 0:
            tool_expr = (
                f'{cls._format_decimal_text(tool_change_hours, max_scale=3)}x{tool_change_count}'
            )
            normal_expr = f'{base_expr}+{tool_expr}'
        if factor != Decimal('1'):
            return f'({normal_expr})x{cls._format_decimal_text(factor, max_scale=3)}={result_text}'
        return f'{normal_expr}={result_text}'

    @classmethod
    def _build_operation_hours_formula(cls, faces: list[Any], exact_face_hours: list[Decimal]) -> str | None:
        valid_faces = [
            face
            for face in faces or []
            if getattr(face, 'plan_hours_formula', None) and getattr(face, 'plan_hours', None) is not None
        ]
        if not valid_faces:
            return None

        lines = []
        hour_values: list[Decimal] = []
        for index, face in enumerate(valid_faces):
            face_label = str(getattr(face, 'face_name', None) or getattr(face, 'face_code', None) or '').strip() or '面'
            lines.append(f'{face_label}: {getattr(face, "plan_hours_formula")}')
            if index < len(exact_face_hours):
                hour_values.append(exact_face_hours[index])

        if len(hour_values) > 1:
            total_hours = sum(hour_values, Decimal('0'))
            total_expr = ' + '.join(cls._format_decimal_text(item, fixed_scale=3) for item in hour_values)
            lines.append(f'合计: {total_expr}={cls._format_decimal_text(total_hours, fixed_scale=3)}')

        return '\n'.join(lines)

    @staticmethod
    def _get_decimal_config(field_name: str) -> Decimal:
        value = getattr(ProgramSheetConfig, field_name, 0)
        try:
            return Decimal(str(value))
        except Exception:
            return Decimal('0')

    @staticmethod
    def _format_decimal_text(
        value: Decimal | None,
        *,
        fixed_scale: int | None = None,
        max_scale: int | None = None,
    ) -> str:
        if value is None:
            return '0'
        decimal_value = value if isinstance(value, Decimal) else Decimal(str(value))
        if fixed_scale is not None:
            quantizer = Decimal('1').scaleb(-fixed_scale)
            return format(decimal_value.quantize(quantizer, rounding=ROUND_HALF_UP), 'f')
        if max_scale is not None:
            quantizer = Decimal('1').scaleb(-max_scale)
            normalized = decimal_value.quantize(quantizer, rounding=ROUND_HALF_UP)
            text = format(normalized.normalize(), 'f')
            return text.rstrip('0').rstrip('.') if '.' in text else text
        text = format(decimal_value.normalize(), 'f')
        return text.rstrip('0').rstrip('.') if '.' in text else text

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

    @classmethod
    def _read_row_value(cls, row: Any, col_index: int) -> Any:
        if col_index <= 0 or len(row) < col_index:
            return None
        return row[col_index - 1].value

    @staticmethod
    def _parse_decimal(value: Any) -> Decimal | None:
        if value in (None, ''):
            return None
        try:
            return Decimal(str(value).replace(',', '').strip())
        except Exception:
            return None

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
