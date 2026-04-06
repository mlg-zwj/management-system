from __future__ import annotations

from copy import deepcopy
from typing import Any

from module_admin.service.contract_table_layout_cleaner import ContractTableLayoutCleaner


class ContractTableCandidateService:
    """Extract and merge candidate rows directly from cleaned tables."""

    @classmethod
    def repair_structured_info(
        cls,
        structured_info: dict[str, Any],
        pdf_data: dict[str, Any],
        contract_type: dict[str, Any],
    ) -> dict[str, Any]:
        if '新模' not in str(contract_type.get('business', '')):
            return structured_info

        container, key = cls._resolve_table_container(structured_info)
        if not container or not key:
            return structured_info

        repaired = deepcopy(structured_info)
        repaired_container, repaired_key = cls._resolve_table_container(repaired)
        table_rows = repaired_container.get(repaired_key)
        repaired_rows = [deepcopy(row) for row in table_rows if isinstance(row, dict)]
        summary_rows, tech_rows = cls._extract_candidate_rows(pdf_data.get('tables', []))
        repaired_rows = cls._merge_rows(repaired_rows, summary_rows, tech_rows)
        repaired_container[repaired_key] = repaired_rows
        return repaired

    @classmethod
    def _resolve_table_container(cls, structured_info: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
        top_level_rows = structured_info.get('表格数据')
        if isinstance(top_level_rows, list):
            return structured_info, '表格数据'

        new_mold_section = structured_info.get('新模开发专项字段')
        if isinstance(new_mold_section, dict) and isinstance(new_mold_section.get('表格数据'), list):
            return new_mold_section, '表格数据'

        return None, None

    @classmethod
    def _extract_candidate_rows(
        cls,
        tables: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        summary_rows: list[dict[str, Any]] = []
        tech_rows: list[dict[str, Any]] = []

        for table in tables:
            cleaned_table = ContractTableLayoutCleaner.clean_table(table.get('data', []))
            if not cleaned_table or len(cleaned_table) < 2:
                continue

            headers = cleaned_table[0]
            if cls._is_summary_table(headers):
                summary_rows.extend(cls._rows_to_dicts(headers, cleaned_table[1:]))
            elif cls._is_tech_table(headers):
                tech_rows.extend(cls._rows_to_dicts(headers, cleaned_table[1:]))

        return summary_rows, tech_rows

    @classmethod
    def _is_summary_table(cls, headers: list[str]) -> bool:
        required = {'序号', '项目编码', '产品型号', '零件名称', '模具编号', '零件图号', '零件号'}
        return len(set(headers) & required) >= 6

    @classmethod
    def _is_tech_table(cls, headers: list[str]) -> bool:
        required = {'序号', '零件名称', '图号', '零件材料', '成型吨位(T)', '模具材料'}
        return len(set(headers) & required) >= 5

    @classmethod
    def _rows_to_dicts(cls, headers: list[str], rows: list[list[str]]) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for row in rows:
            if not any(str(cell or '').strip() for cell in row):
                continue
            item = {headers[index]: row[index] if index < len(row) else '' for index in range(len(headers))}
            items.append(item)
        return items

    @classmethod
    def _merge_rows(
        cls,
        llm_rows: list[dict[str, Any]],
        summary_rows: list[dict[str, Any]],
        tech_rows: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        rows = [cls._normalize_llm_row(row) for row in llm_rows]
        known_keys = {cls._row_key(row) for row in rows if cls._row_key(row)}

        for summary_row in summary_rows:
            normalized = cls._normalize_summary_row(summary_row)
            key = cls._row_key(normalized)
            if key and key not in known_keys:
                rows.append(normalized)
                known_keys.add(key)

        for tech_row in tech_rows:
            normalized = cls._normalize_tech_row(tech_row)
            key = cls._row_key(normalized)
            if not key:
                continue

            existing = next((row for row in rows if cls._row_key(row) == key), None)
            if existing:
                for field, value in normalized.items():
                    if value and not existing.get(field):
                        existing[field] = value
            else:
                rows.append(normalized)
                known_keys.add(key)

        return rows

    @classmethod
    def _normalize_llm_row(cls, row: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(row)
        if '图号' in normalized and '零件图号' not in normalized:
            normalized['零件图号'] = normalized.get('图号')
        return normalized

    @classmethod
    def _normalize_summary_row(cls, row: dict[str, Any]) -> dict[str, Any]:
        return {
            '序号': row.get('序号'),
            '项目编码': row.get('项目编码'),
            '产品型号': row.get('产品型号'),
            '零件名称': row.get('零件名称'),
            '零件图号': row.get('零件图号'),
            '物料号': row.get('零件号'),
            '客户模具编号': row.get('模具编号'),
        }

    @classmethod
    def _normalize_tech_row(cls, row: dict[str, Any]) -> dict[str, Any]:
        return {
            '序号': row.get('序号'),
            '零件名称': row.get('零件名称'),
            '零件图号': row.get('图号'),
            '零件材料': row.get('零件材料'),
            '模具材料': row.get('模具材料'),
            '设备吨位': row.get('成型吨位(T)'),
            '型腔数': row.get('模具穴数'),
            '模具寿命': row.get('模具寿命(万次)'),
            '免费样件数量': row.get('样件要求'),
        }

    @classmethod
    def _row_key(cls, row: dict[str, Any]) -> str:
        drawing_no = str(row.get('零件图号') or '').strip()
        if drawing_no:
            return drawing_no
        mold_no = str(row.get('客户模具编号') or '').strip()
        if mold_no:
            return mold_no
        return str(row.get('零件名称') or '').strip()
