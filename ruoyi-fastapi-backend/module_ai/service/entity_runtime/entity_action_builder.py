import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from utils.common_util import CamelCaseUtil, SnakeCaseUtil

from .entity_meta_registry import EntityMetaRegistry
from .table_doc_loader import TableDocLoader


class EntityActionBuilder:
    _AUTO_FORM_EXCLUDED_COLUMNS = {
        'id',
        'is_deleted',
        'created_at',
        'updated_at',
        'created_by',
        'updated_by',
        'created_by_name',
    }

    @classmethod
    def build_query_action(
        cls,
        table_name: str,
        rows: list[dict[str, Any]],
        filters: dict[str, Any] | None,
        limit: int,
        order_by: str | None,
    ) -> dict[str, Any]:
        entity_meta = EntityMetaRegistry.get_entity_meta(table_name)
        config = entity_meta['query_ui']
        entity_title = entity_meta.get('entity_title', table_name)
        route_title = entity_meta.get('route_title') or config.get('route_title') or f'{entity_title}管理'
        route_query = cls._build_route_query(config, filters, limit)
        preview_rows = CamelCaseUtil.transform_result(rows)
        returned_count = len(rows)
        return {
            'id': f'{table_name}_query_result',
            'type': 'entity_query_result',
            'actionKind': 'query',
            'title': config.get('title') or f'{entity_title}查询结果',
            'entityTitle': entity_title,
            'routeTitle': route_title,
            'routePath': entity_meta.get('route_path') or config.get('route_path'),
            'routeQuery': route_query,
            'openPageLabel': config.get('open_page_label') or '打开管理页',
            'openDialogLabel': config.get('open_dialog_label') or '弹窗查看结果',
            'tableName': table_name,
            'returnedCount': returned_count,
            'orderBy': order_by,
            'filters': cls.to_jsonable(filters or {}),
            'summaryText': (
                f'本次 AI 查询返回 {returned_count} 条{entity_title}记录，'
                f'可在弹窗内快速查看，也可以打开{route_title}页继续操作。'
            ),
            'tableColumns': cls.to_jsonable(config.get('table_columns', [])),
            'previewRows': cls.to_jsonable(preview_rows),
            'fetchConfig': {
                'url': config.get('list_api_url'),
                'method': 'get',
                'params': cls.to_jsonable(route_query),
                'rowsPath': 'rows',
                'totalPath': 'total',
            },
        }

    @classmethod
    def build_create_action(cls, table_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        entity_meta = EntityMetaRegistry.get_entity_meta(table_name)
        config = entity_meta['create_ui']
        resolved_form_schema = cls._build_resolved_form_schema(table_name)
        draft_data = CamelCaseUtil.transform_result(payload)
        entity_title = entity_meta.get('entity_title', table_name)
        route_title = entity_meta.get('route_title') or config.get('route_title') or f'{entity_title}管理'
        return {
            'id': f'{table_name}_create_preview',
            'type': 'entity_create_preview',
            'actionKind': 'create',
            'title': config.get('title') or f'{entity_title}新增草稿',
            'entityTitle': entity_title,
            'tableName': table_name,
            'routeTitle': route_title,
            'routePath': entity_meta.get('route_path') or config.get('route_path'),
            'routeQuery': {'pageNum': 1, 'pageSize': 10},
            'openPageLabel': config.get('open_page_label') or '打开管理页',
            'directSubmitLabel': config.get('direct_submit_label') if cls._can_direct_submit_create(table_name, draft_data) else None,
            'editDialogLabel': config.get('edit_dialog_label') or '弹窗编辑新增',
            'draftData': cls.to_jsonable(draft_data),
            'summaryFields': cls.to_jsonable(config.get('summary_fields', [])),
            'formSchema': cls.to_jsonable(resolved_form_schema),
            'submitConfig': {
                'url': config.get('submit_url') or entity_meta.get('submit_base_url'),
                'method': config.get('submit_method', 'post'),
                'payloadMode': 'body',
            },
        }

    @classmethod
    def build_update_action(
        cls,
        table_name: str,
        filters: dict[str, Any],
        payload: dict[str, Any],
        matched_count: int,
        preview_rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        entity_meta = EntityMetaRegistry.get_entity_meta(table_name)
        create_config = entity_meta['create_ui']
        query_config = entity_meta['query_ui']
        resolved_form_schema = cls._build_resolved_form_schema(table_name)
        entity_title = entity_meta.get('entity_title', table_name)
        route_title = entity_meta.get('route_title') or query_config.get('route_title') or f'{entity_title}管理'
        preview_rows_camel = CamelCaseUtil.transform_result(preview_rows)
        single_preview_row = preview_rows_camel[0] if len(preview_rows_camel) == 1 else {}
        draft_data = cls._merge_action_payload(single_preview_row, CamelCaseUtil.transform_result(payload))
        allow_form_submit = cls._can_direct_submit_update(table_name, draft_data)
        return {
            'id': f'{table_name}_update_preview',
            'type': 'entity_update_preview',
            'actionKind': 'update',
            'title': f'{entity_title}修改预览',
            'entityTitle': entity_title,
            'tableName': table_name,
            'routeTitle': route_title,
            'routePath': entity_meta.get('route_path') or query_config.get('route_path'),
            'routeQuery': cls._build_route_query(query_config, filters, len(preview_rows) or 10),
            'openPageLabel': query_config.get('open_page_label') or '打开管理页',
            'openDialogLabel': query_config.get('open_dialog_label') or '弹窗查看结果',
            'directSubmitLabel': '直接修改' if allow_form_submit else None,
            'editDialogLabel': '弹窗编辑修改' if allow_form_submit else None,
            'filters': cls.to_jsonable(filters),
            'updateData': cls.to_jsonable(CamelCaseUtil.transform_result(payload)),
            'draftData': cls.to_jsonable(draft_data),
            'matchedCount': matched_count,
            'summaryFields': cls.to_jsonable(create_config.get('summary_fields', [])),
            'formSchema': cls.to_jsonable(resolved_form_schema) if allow_form_submit else [],
            'tableColumns': cls.to_jsonable(query_config.get('table_columns', [])),
            'previewRows': cls.to_jsonable(preview_rows_camel),
            'summaryText': cls._build_update_summary_text(entity_title, matched_count, filters, allow_form_submit),
            'submitConfig': (
                {
                    'url': entity_meta.get('submit_base_url'),
                    'method': 'put',
                    'payloadMode': 'body',
                }
                if allow_form_submit
                else None
            ),
            'fetchConfig': {
                'url': query_config.get('list_api_url'),
                'method': 'get',
                'params': cls.to_jsonable(cls._build_route_query(query_config, filters, len(preview_rows) or 10)),
                'rowsPath': 'rows',
                'totalPath': 'total',
            },
        }

    @classmethod
    def build_delete_action(
        cls,
        table_name: str,
        filters: dict[str, Any],
        matched_count: int,
        preview_rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        entity_meta = EntityMetaRegistry.get_entity_meta(table_name)
        query_config = entity_meta['query_ui']
        create_config = entity_meta['create_ui']
        entity_title = entity_meta.get('entity_title', table_name)
        route_title = entity_meta.get('route_title') or query_config.get('route_title') or f'{entity_title}管理'
        preview_rows_camel = CamelCaseUtil.transform_result(preview_rows)
        single_preview_row = preview_rows_camel[0] if len(preview_rows_camel) == 1 else {}
        allow_direct_submit = cls._can_direct_submit_delete(table_name, single_preview_row)
        return {
            'id': f'{table_name}_delete_preview',
            'type': 'entity_delete_preview',
            'actionKind': 'delete',
            'title': f'{entity_title}删除预览',
            'entityTitle': entity_title,
            'tableName': table_name,
            'routeTitle': route_title,
            'routePath': entity_meta.get('route_path') or query_config.get('route_path'),
            'routeQuery': cls._build_route_query(query_config, filters, len(preview_rows) or 10),
            'openPageLabel': query_config.get('open_page_label') or '打开管理页',
            'openDialogLabel': query_config.get('open_dialog_label') or '弹窗查看结果',
            'directSubmitLabel': '直接删除' if allow_direct_submit else None,
            'filters': cls.to_jsonable(filters),
            'draftData': cls.to_jsonable(single_preview_row),
            'matchedCount': matched_count,
            'summaryFields': cls.to_jsonable(create_config.get('summary_fields', [])),
            'tableColumns': cls.to_jsonable(query_config.get('table_columns', [])),
            'previewRows': cls.to_jsonable(preview_rows_camel),
            'summaryText': cls._build_delete_summary_text(entity_title, matched_count, filters, allow_direct_submit),
            'submitConfig': (
                {
                    'urlTemplate': f"{entity_meta.get('submit_base_url')}/{{{entity_meta.get('primary_prop')}}}",
                    'method': 'delete',
                    'payloadMode': 'none',
                }
                if allow_direct_submit
                else None
            ),
            'fetchConfig': {
                'url': query_config.get('list_api_url'),
                'method': 'get',
                'params': cls.to_jsonable(cls._build_route_query(query_config, filters, len(preview_rows) or 10)),
                'rowsPath': 'rows',
                'totalPath': 'total',
            },
        }

    @classmethod
    def build_update_action_from_query_action(cls, action: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(action, dict):
            return None
        table_name = str(action.get('tableName') or '').strip()
        if not table_name:
            return None
        entity_meta = EntityMetaRegistry.find_entity_meta(table_name)
        if not entity_meta:
            return None
        preview_rows = action.get('previewRows') or []
        if not isinstance(preview_rows, list) or len(preview_rows) != 1:
            return None
        primary_key = entity_meta.get('primary_key')
        primary_prop = entity_meta.get('primary_prop')
        row = preview_rows[0] if isinstance(preview_rows[0], dict) else {}
        primary_value = row.get(primary_prop)
        if primary_value in (None, ''):
            return None
        filters = {primary_key: primary_value}
        preview_rows_snake = [SnakeCaseUtil.transform_result(row)]
        return cls.build_update_action(table_name, filters, {}, 1, preview_rows_snake)

    @classmethod
    def build_table_schema_summary_with_docs(cls, table_name: str, columns: list[dict[str, Any]]) -> str:
        column_comments = TableDocLoader.get_markdown_column_comments(table_name)
        lines = [f'数据表 {table_name} 共 {len(columns)} 个字段。', '字段定义如下:']
        for index, column in enumerate(columns, start=1):
            column_name = column.get('column_name') or '-'
            data_type = column.get('data_type') or '-'
            nullable = '可空' if str(column.get('is_nullable') or '').upper() == 'YES' else '非空'
            default = column.get('column_default')
            detail = f'{index}. {column_name}: {data_type}，{nullable}'
            if column_comments.get(column_name):
                detail += f'，说明={column_comments[column_name]}'
            if default not in (None, ''):
                detail += f'，默认值={cls._format_value(default)}'
            lines.append(detail)
        return '\n'.join(lines)

    @classmethod
    def build_query_result_summary(
        cls,
        table_name: str,
        rows: list[dict[str, Any]],
        filters: dict[str, Any] | None,
        order_by: str | None,
        limit: int,
    ) -> str:
        count = len(rows)
        lines = [f'查询结果: 表 {table_name} 共返回 {count} 条记录。']
        if filters:
            lines.append(f'筛选条件: {cls._format_key_value_pairs(filters, table_name)}。')
        if order_by:
            lines.append(f'排序方式: {order_by}。')
        lines.append(f'查询上限: {max(1, min(int(limit or 20), 100))} 条。')
        if not rows:
            lines.append('没有匹配到记录。')
            return '\n'.join(lines)
        summary_columns = cls._select_summary_columns(rows)
        labels = ', '.join(cls._display_column_name(table_name, column) for column in summary_columns)
        lines.append(f'建议关注字段: {labels}。')
        lines.append('记录摘要:')
        for index, row in enumerate(rows, start=1):
            lines.append(f'{index}. {cls._format_row_summary(table_name, row, summary_columns)}')
        return '\n'.join(lines)

    @classmethod
    def to_jsonable(cls, value: Any) -> Any:
        return json.loads(cls.json_dumps(value))

    @classmethod
    def json_dumps(cls, payload: Any) -> str:
        return json.dumps(payload, ensure_ascii=False, default=cls._json_default)

    @classmethod
    def _build_route_query(
        cls, config: dict[str, Any], filters: dict[str, Any] | None, limit: int
    ) -> dict[str, Any]:
        route_query: dict[str, Any] = {
            'pageNum': 1,
            'pageSize': max(1, min(int(limit or 20), 100)),
        }
        filter_mapping = config.get('route_query_mapping', {})
        for source_key, target_key in filter_mapping.items():
            if filters and source_key in filters and filters[source_key] not in (None, ''):
                route_query[target_key] = filters[source_key]
        return route_query

    @classmethod
    def _merge_action_payload(cls, base_payload: dict[str, Any], override_payload: dict[str, Any]) -> dict[str, Any]:
        merged = cls.to_jsonable(base_payload or {})
        merged.update(cls.to_jsonable(override_payload or {}))
        return merged

    @classmethod
    def _build_resolved_form_schema(cls, table_name: str) -> list[dict[str, Any]]:
        entity_meta = EntityMetaRegistry.get_entity_meta(table_name)
        create_config = entity_meta.get('create_ui', {})
        configured_schema = [dict(item) for item in create_config.get('form_schema', [])]
        existing_props = {item.get('prop') for item in configured_schema if item.get('prop')}
        primary_key = entity_meta.get('primary_key')
        for column in TableDocLoader.get_markdown_table_columns(table_name):
            column_name = column.get('column_name')
            if not column_name or column_name in cls._AUTO_FORM_EXCLUDED_COLUMNS or column_name == primary_key:
                continue
            prop = CamelCaseUtil.snake_to_camel(column_name)
            if prop in existing_props:
                continue
            configured_schema.append(cls._build_generated_form_field(table_name, column_name))
            existing_props.add(prop)
        return configured_schema

    @classmethod
    def _build_generated_form_field(cls, table_name: str, column_name: str) -> dict[str, Any]:
        data_type = TableDocLoader.get_markdown_column_types(table_name).get(column_name, '')
        field: dict[str, Any] = {
            'prop': CamelCaseUtil.snake_to_camel(column_name),
            'label': cls._display_column_name(table_name, column_name),
            'component': cls._infer_form_component(data_type),
            'formSpan': 24 if 'text' in data_type.lower() else 12,
        }
        lowered_type = data_type.lower()
        if field['component'] == 'number':
            field['precision'] = 2 if any(token in lowered_type for token in ('decimal', 'numeric', 'real', 'double', 'float')) else 0
        return field

    @classmethod
    def _infer_form_component(cls, data_type: str) -> str:
        lowered_type = (data_type or '').lower()
        if any(token in lowered_type for token in ('datetime', 'timestamp', 'date', 'time')):
            return 'date'
        if any(token in lowered_type for token in ('decimal', 'numeric', 'real', 'double', 'float', 'int', 'serial')):
            return 'number'
        if 'text' in lowered_type:
            return 'textarea'
        return 'input'

    @classmethod
    def _build_update_summary_text(
        cls, entity_title: str, matched_count: int, filters: dict[str, Any], allow_form_submit: bool
    ) -> str:
        filter_text = cls._format_key_value_pairs(filters) if filters else '无'
        if allow_form_submit:
            return (
                f'本次准备修改 {matched_count} 条{entity_title}记录，'
                f'筛选条件为 {filter_text}。当前仅支持对唯一命中记录直接弹窗编辑或直接提交。'
            )
        return (
            f'本次准备修改 {matched_count} 条{entity_title}记录，'
            f'筛选条件为 {filter_text}。请先在弹窗内核对命中记录，或打开管理页继续处理。'
        )

    @classmethod
    def _build_delete_summary_text(
        cls, entity_title: str, matched_count: int, filters: dict[str, Any], allow_direct_submit: bool
    ) -> str:
        filter_text = cls._format_key_value_pairs(filters) if filters else '无'
        if allow_direct_submit:
            return (
                f'本次准备删除 {matched_count} 条{entity_title}记录，'
                f'筛选条件为 {filter_text}。当前已锁定唯一记录，可直接删除。'
            )
        return (
            f'本次准备删除 {matched_count} 条{entity_title}记录，'
            f'筛选条件为 {filter_text}。请先核对影响范围，或打开管理页继续处理。'
        )

    @classmethod
    def _can_direct_submit_create(cls, table_name: str, payload: dict[str, Any]) -> bool:
        config = EntityMetaRegistry.get_entity_meta(table_name).get('create_ui', {})
        required_fields = config.get('required_fields', [])
        return all(payload.get(field) not in (None, '') for field in required_fields)

    @classmethod
    def _can_direct_submit_update(cls, table_name: str, payload: dict[str, Any]) -> bool:
        entity_meta = EntityMetaRegistry.get_entity_meta(table_name)
        primary_prop = entity_meta.get('primary_prop')
        return bool(primary_prop and payload.get(primary_prop) not in (None, ''))

    @classmethod
    def _can_direct_submit_delete(cls, table_name: str, payload: dict[str, Any]) -> bool:
        entity_meta = EntityMetaRegistry.get_entity_meta(table_name)
        primary_prop = entity_meta.get('primary_prop')
        return bool(primary_prop and payload.get(primary_prop) not in (None, ''))

    @classmethod
    def _select_summary_columns(cls, rows: list[dict[str, Any]], max_columns: int = 6) -> list[str]:
        if not rows:
            return []
        candidate_columns = list(rows[0].keys())
        priority_tokens = ['id', 'no', 'code', 'name', 'title', 'project', 'contract', 'customer', 'type', 'status', 'source', 'start', 'end', 'date', 'time', 'amount', 'price', 'count', 'remark']
        scored_columns: list[tuple[int, int, str]] = []
        for index, column in enumerate(candidate_columns):
            lowered = column.lower()
            priority = next((rank for rank, token in enumerate(priority_tokens) if token in lowered), len(priority_tokens))
            has_value = any(row.get(column) not in (None, '', []) for row in rows)
            if has_value:
                scored_columns.append((priority, index, column))
        scored_columns.sort()
        selected = [column for _, _, column in scored_columns[:max_columns]]
        return selected or candidate_columns[:max_columns]

    @classmethod
    def _format_row_summary(cls, table_name: str, row: dict[str, Any], columns: list[str]) -> str:
        pairs = []
        for column in columns:
            if column not in row:
                continue
            value = row.get(column)
            if value in (None, '', []):
                continue
            pairs.append(f'{cls._display_column_name(table_name, column)}={cls._format_field_value(table_name, column, value)}')
        if pairs:
            return '，'.join(pairs)
        fallback_pairs = [
            f'{cls._display_column_name(table_name, key)}={cls._format_field_value(table_name, key, value)}'
            for key, value in list(row.items())[:3]
        ]
        return '，'.join(fallback_pairs) if fallback_pairs else '空记录'

    @classmethod
    def _format_key_value_pairs(cls, payload: dict[str, Any], table_name: str | None = None) -> str:
        return '，'.join(
            f'{cls._display_column_name(table_name, key)}={cls._format_field_value(table_name, key, value)}'
            for key, value in payload.items()
        )

    @classmethod
    def _display_column_name(cls, table_name: str | None, column_name: str) -> str:
        if table_name:
            table_mapping = (EntityMetaRegistry.find_entity_meta(table_name) or {}).get('column_labels', {})
            if column_name in table_mapping:
                return table_mapping[column_name]
            markdown_comments = TableDocLoader.get_markdown_column_comments(table_name)
            if column_name in markdown_comments:
                return markdown_comments[column_name]
        return column_name

    @classmethod
    def _format_field_value(cls, table_name: str | None, column_name: str, value: Any) -> str:
        mapping = {}
        if table_name:
            mapping = (EntityMetaRegistry.find_entity_meta(table_name) or {}).get('value_mappings', {}).get(column_name, {})
        normalized_value = cls._normalize_mapping_key(value)
        if normalized_value in mapping:
            return mapping[normalized_value]
        return cls._format_value(value)

    @classmethod
    def _normalize_mapping_key(cls, value: Any) -> str:
        if isinstance(value, Decimal):
            return str(int(value)) if value == int(value) else str(float(value))
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        if isinstance(value, int):
            return str(value)
        text = str(value).strip()
        if text.endswith('.0'):
            return text[:-2]
        return text

    @classmethod
    def _format_value(cls, value: Any, max_length: int = 40) -> str:
        if isinstance(value, Decimal):
            text = str(float(value))
        elif isinstance(value, (datetime, date)):
            text = value.isoformat()
        elif isinstance(value, (dict, list)):
            text = cls.json_dumps(value)
        else:
            text = str(value)
        text = text.replace('\r', ' ').replace('\n', ' ').strip()
        if len(text) > max_length:
            return text[: max_length - 3] + '...'
        return text

    @classmethod
    def _json_default(cls, value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return str(value)
