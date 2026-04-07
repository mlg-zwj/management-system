import re
from pathlib import Path
from typing import Any


class TableDocLoader:
    _MARKDOWN_TABLE_DOC_CACHE: dict[str, dict[str, Any]] | None = None

    @classmethod
    def _project_root(cls) -> Path:
        return Path(__file__).resolve().parents[4]

    @classmethod
    def get_markdown_table_doc_path(cls) -> Path | None:
        candidate_paths = [
            cls._project_root() / 'doc' / '数据库表.md',
            cls._project_root() / '数据库表.md',
            Path.cwd() / 'doc' / '数据库表.md',
            Path.cwd() / '数据库表.md',
        ]
        for path in candidate_paths:
            if path.exists() and path.is_file():
                return path
        return None

    @classmethod
    def get_markdown_table_docs(cls) -> dict[str, dict[str, Any]]:
        if cls._MARKDOWN_TABLE_DOC_CACHE is not None:
            return cls._MARKDOWN_TABLE_DOC_CACHE

        doc_path = cls.get_markdown_table_doc_path()
        if not doc_path:
            cls._MARKDOWN_TABLE_DOC_CACHE = {}
            return cls._MARKDOWN_TABLE_DOC_CACHE

        try:
            content = doc_path.read_text(encoding='utf-8')
        except OSError:
            cls._MARKDOWN_TABLE_DOC_CACHE = {}
            return cls._MARKDOWN_TABLE_DOC_CACHE

        cls._MARKDOWN_TABLE_DOC_CACHE = cls._parse_markdown_table_docs(content)
        return cls._MARKDOWN_TABLE_DOC_CACHE

    @classmethod
    def _parse_markdown_table_docs(cls, content: str) -> dict[str, dict[str, Any]]:
        docs: dict[str, dict[str, Any]] = {}
        current_table: str | None = None
        current_section: str | None = None
        lines = content.splitlines()
        index = 0

        while index < len(lines):
            line = lines[index].strip()
            section_match = re.match(r'^##\s+(.+)$', line)
            if section_match:
                current_section = section_match.group(1).strip()
                index += 1
                continue

            table_match = re.match(r'^###\s+\d+\.\s+([A-Za-z0-9_]+)\s*-\s*(.+)$', line)
            if table_match:
                current_table = table_match.group(1).strip()
                docs[current_table] = {
                    'table_name': current_table,
                    'title': table_match.group(2).strip(),
                    'section': current_section,
                    'columns': [],
                    'column_comments': {},
                    'column_types': {},
                }
                index += 1
                continue

            if current_table and line.startswith('|'):
                row_cells = cls._split_markdown_row(line)
                if len(row_cells) >= 3 and row_cells[0] == '字段名':
                    index += 2
                    while index < len(lines):
                        row_line = lines[index].strip()
                        if not row_line.startswith('|'):
                            break
                        cells = cls._split_markdown_row(row_line)
                        if len(cells) >= 3 and cells[0] != '---':
                            column_name = cells[0]
                            column_type = cells[1]
                            column_comment = cells[2]
                            docs[current_table]['columns'].append(
                                {
                                    'column_name': column_name,
                                    'data_type': column_type,
                                    'comment': column_comment,
                                }
                            )
                            docs[current_table]['column_comments'][column_name] = column_comment
                            docs[current_table]['column_types'][column_name] = column_type
                        index += 1
                    continue

            index += 1

        return docs

    @classmethod
    def _split_markdown_row(cls, line: str) -> list[str]:
        return [cell.strip() for cell in line.strip().strip('|').split('|')]

    @classmethod
    def get_markdown_table_doc(cls, table_name: str) -> dict[str, Any]:
        return cls.get_markdown_table_docs().get(table_name, {})

    @classmethod
    def get_markdown_table_columns(cls, table_name: str) -> list[dict[str, Any]]:
        return cls.get_markdown_table_doc(table_name).get('columns', [])

    @classmethod
    def get_markdown_column_comments(cls, table_name: str) -> dict[str, str]:
        return cls.get_markdown_table_doc(table_name).get('column_comments', {})

    @classmethod
    def get_markdown_column_types(cls, table_name: str) -> dict[str, str]:
        return cls.get_markdown_table_doc(table_name).get('column_types', {})
