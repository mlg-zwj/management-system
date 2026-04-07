from __future__ import annotations

import re


class ContractTableLayoutCleaner:
    """Clean contract tables with vertical headers / stacked cell content."""

    @classmethod
    def clean_table(cls, table_data: list[list[str]]) -> list[list[str]]:
        if not table_data:
            return table_data

        if cls._is_vertical_label_fragment(table_data):
            return []

        normalized_headers = cls._normalize_headers(table_data[0])
        if cls._is_vertical_tech_agreement_table(normalized_headers):
            return cls._clean_vertical_tech_agreement_table(table_data, normalized_headers)

        return table_data

    @classmethod
    def _is_vertical_label_fragment(cls, table_data: list[list[str]]) -> bool:
        if not table_data or any(len(row) != 1 for row in table_data):
            return False
        if len(table_data) > 8:
            return False

        values = [cls._compact_text(row[0]) for row in table_data if row]
        values = [value for value in values if value]
        if len(values) < 2:
            return False

        return all(len(value) <= 2 for value in values)

    @classmethod
    def _normalize_headers(cls, header_row: list[str]) -> list[str]:
        return [cls._compact_text(cell).replace(' ', '') for cell in header_row]

    @classmethod
    def _is_vertical_tech_agreement_table(cls, normalized_headers: list[str]) -> bool:
        expected_headers = {
            '序号',
            '零件名称',
            '图号',
            '零件材料',
            '成型吨位(T)',
            '模具材料',
            '模具穴数',
            '工程数',
            '产品要求',
            '样件要求',
        }
        return len(set(normalized_headers) & expected_headers) >= 8

    @classmethod
    def _clean_vertical_tech_agreement_table(
        cls,
        table_data: list[list[str]],
        normalized_headers: list[str],
    ) -> list[list[str]]:
        cleaned_rows: list[list[str]] = [normalized_headers]

        for row in table_data[1:]:
            if not any(cls._compact_text(cell) for cell in row):
                continue

            cleaned_row = list(row[: len(normalized_headers)]) + [''] * max(0, len(normalized_headers) - len(row))
            header_to_index = {header: index for index, header in enumerate(normalized_headers)}

            drawing_no = cls._clean_drawing_no(cleaned_row[header_to_index['图号']])
            part_material = cls._clean_part_material(cleaned_row[header_to_index['零件材料']])

            for index, header in enumerate(normalized_headers):
                cell = cleaned_row[index]
                if header == '零件名称':
                    cleaned_row[index] = cls._clean_part_name(cell, drawing_no=drawing_no, part_material=part_material)
                elif header == '图号':
                    cleaned_row[index] = drawing_no
                elif header == '零件材料':
                    cleaned_row[index] = part_material
                elif header == '成型吨位(T)':
                    cleaned_row[index] = cls._join_lines(cell, '/')
                elif header == '模具材料':
                    cleaned_row[index] = cls._join_lines(cell, '\n')
                elif header == '模具穴数':
                    cleaned_row[index] = cls._compact_text(cell)
                elif header == '工程数':
                    cleaned_row[index] = cls._join_lines(cell, '\n')
                elif header in {'产品要求', '样件要求'}:
                    cleaned_row[index] = cls._join_lines(cell, '\n')
                else:
                    cleaned_row[index] = cls._join_lines(cell, '')

            cleaned_rows.append(cleaned_row)

        return cleaned_rows

    @classmethod
    def _clean_part_name(cls, value: str, drawing_no: str, part_material: str) -> str:
        collapsed = cls._collapse_value(value)
        for marker in [drawing_no, part_material, '定尺料', '原色']:
            if marker and marker in collapsed:
                collapsed = collapsed.split(marker, 1)[0]
        collapsed = re.sub(r'\d{6,}$', '', collapsed)
        collapsed = re.sub(r'[A-Z]{1,3}\d{2,}[A-Z]*$', '', collapsed)
        return collapsed.strip('\\/ -')

    @classmethod
    def _clean_drawing_no(cls, value: str) -> str:
        collapsed = cls._collapse_value(value)
        match = re.search(r'[A-Z][A-Z0-9-]{5,}', collapsed)
        return match.group(0) if match else collapsed

    @classmethod
    def _clean_part_material(cls, value: str) -> str:
        return cls._compact_text(value)

    @classmethod
    def _collapse_value(cls, value: str) -> str:
        text = str(value or '')
        text = text.replace('\\N', '\n').replace('\\n', '\n').replace('\\', '\n')
        parts = [part.strip() for part in re.split(r'[\r\n]+', text) if part and part.strip()]
        return ''.join(parts)

    @classmethod
    def _compact_text(cls, value: str) -> str:
        collapsed = cls._collapse_value(value)
        return re.sub(r'\s+', '', collapsed)

    @classmethod
    def _join_lines(cls, value: str, separator: str) -> str:
        text = str(value or '').replace('\\N', '\n').replace('\\n', '\n')
        parts = [part.strip() for part in re.split(r'[\r\n]+', text) if part and part.strip()]
        return separator.join(parts)
