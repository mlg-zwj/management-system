from __future__ import annotations

from copy import deepcopy
import re
from typing import Any


class ContractAnalysisNormalizer:
    """Normalize LLM contract analysis results into stable downstream rows."""

    TABLE_DATA_KEY = '表格数据'
    RAW_TABLE_DATA_KEY = '原始表格数据'
    WARNING_KEY = '归一化告警'
    NORMALIZED_META_KEY = '_normalization'

    SPLITTABLE_SECTION_FIELDS = {
        '新模开发专项字段': ['项目编码', '物料号', '客户模具编号'],
        '改模专项字段': ['原模具编号'],
        '备模专项字段': ['首模关联编号'],
    }

    MULTI_VALUE_SEPARATOR_RE = re.compile(r'[/／、,，;；\r\n]+')
    MISSING_PLACEHOLDERS = {'', '未找到', '无', '无信息', '-', '--', 'N/A', 'NA', 'null', 'None'}

    @classmethod
    def normalize_analysis_results(cls, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [cls.normalize_analysis_result(result) for result in results]

    @classmethod
    def normalize_analysis_result(cls, result: dict[str, Any]) -> dict[str, Any]:
        normalization_meta = result.get(cls.NORMALIZED_META_KEY)
        if isinstance(normalization_meta, dict) and normalization_meta.get('applied') is True:
            return deepcopy(result)

        normalized = deepcopy(result)
        section_summaries: list[dict[str, Any]] = []

        for section_name, split_fields in cls.SPLITTABLE_SECTION_FIELDS.items():
            section = normalized.get(section_name)
            if not isinstance(section, dict):
                continue

            table_rows = section.get(cls.TABLE_DATA_KEY)
            if not isinstance(table_rows, list):
                continue

            if cls.RAW_TABLE_DATA_KEY not in section:
                section[cls.RAW_TABLE_DATA_KEY] = deepcopy(table_rows)

            normalized_rows, warnings = cls._normalize_table_rows(table_rows, split_fields)
            section[cls.TABLE_DATA_KEY] = normalized_rows
            if warnings:
                existing_warnings = section.get(cls.WARNING_KEY)
                if isinstance(existing_warnings, list):
                    existing_warnings.extend(warnings)
                else:
                    section[cls.WARNING_KEY] = warnings

            section_summaries.append(
                {
                    'section': section_name,
                    'rawRowCount': len(table_rows),
                    'normalizedRowCount': len(normalized_rows),
                    'warnings': len(warnings),
                }
            )

        normalized[cls.NORMALIZED_META_KEY] = {
            'applied': True,
            'sections': section_summaries,
        }
        return normalized

    @classmethod
    def _normalize_table_rows(
        cls,
        rows: list[dict[str, Any]],
        split_fields: list[str],
    ) -> tuple[list[dict[str, Any]], list[str]]:
        normalized_rows: list[dict[str, Any]] = []
        warnings: list[str] = []

        for row_index, row in enumerate(rows, start=1):
            if not isinstance(row, dict):
                normalized_rows.append(row)
                continue

            expanded_rows, warning = cls._expand_row(row, split_fields)
            normalized_rows.extend(expanded_rows)
            if warning:
                warnings.append(f'第{row_index}行: {warning}')

        return normalized_rows, warnings

    @classmethod
    def _expand_row(
        cls,
        row: dict[str, Any],
        split_fields: list[str],
    ) -> tuple[list[dict[str, Any]], str | None]:
        split_values = {
            field: cls._split_multi_value(row.get(field))
            for field in split_fields
        }
        multi_counts = {field: len(values) for field, values in split_values.items() if len(values) > 1}
        if not multi_counts:
            return [dict(row)], None

        distinct_counts = sorted(set(multi_counts.values()))
        if len(distinct_counts) > 1:
            detail = ', '.join(f'{field}={count}' for field, count in multi_counts.items())
            return [dict(row)], f'多值字段数量不一致，未自动拆分（{detail}）'

        row_count = distinct_counts[0]
        expanded_rows: list[dict[str, Any]] = []
        for index in range(row_count):
            expanded_row = dict(row)
            for field in split_fields:
                values = split_values[field]
                if len(values) == row_count:
                    expanded_row[field] = values[index]
                elif len(values) == 1:
                    expanded_row[field] = values[0]
                elif len(values) == 0:
                    expanded_row[field] = ''
            expanded_rows.append(expanded_row)

        return expanded_rows, None

    @classmethod
    def _split_multi_value(cls, value: Any) -> list[str]:
        text = cls._clean(value)
        if cls._is_missing_placeholder(text):
            return []

        parts = [cls._clean(part) for part in cls.MULTI_VALUE_SEPARATOR_RE.split(text)]
        parts = [part for part in parts if not cls._is_missing_placeholder(part)]
        if len(parts) <= 1:
            return [text]

        deduped_parts: list[str] = []
        seen: set[str] = set()
        for part in parts:
            if part in seen:
                continue
            seen.add(part)
            deduped_parts.append(part)
        return deduped_parts

    @classmethod
    def _clean(cls, value: Any) -> str:
        if value is None:
            return ''
        text = str(value).strip()
        return '' if text.lower() == 'nan' else text

    @classmethod
    def _is_missing_placeholder(cls, value: Any) -> bool:
        return cls._clean(value) in cls.MISSING_PLACEHOLDERS
