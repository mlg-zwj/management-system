import re
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_ai.entity.vo.ai_skill_vo import AiSkillModel
from utils.common_util import SnakeCaseUtil

from .entity_action_builder import EntityActionBuilder
from .entity_meta_registry import EntityMetaRegistry
from .table_doc_loader import TableDocLoader


class SqlToolService:
    _IDENTIFIER_PATTERN = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
    _ORDER_BY_PATTERN = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(\s+(asc|desc))?$', re.IGNORECASE)

    @classmethod
    def build_tools(cls, query_db: AsyncSession, skill: AiSkillModel, allowed_tables: list[str]) -> list[Any]:
        if skill.skill_code != 'db_assistant':
            return []
        if not allowed_tables:
            raise ServiceException(message='数据库技能未配置可访问的数据表')

        try:
            from langchain_core.tools import tool
        except ImportError as exc:
            raise ServiceException(message='缺少 langchain-core 依赖，无法加载技能工具') from exc

        @tool
        async def list_allowed_tables() -> str:
            """列出当前技能允许访问的业务表。"""
            return f"当前技能允许访问以下数据表: {', '.join(allowed_tables)}。"

        @tool
        async def describe_table(table_name: str) -> str:
            """查看指定表的字段定义，table_name 必须是允许访问的表名。"""
            normalized_table = cls._validate_table_name(table_name, allowed_tables)
            sql = text(
                """
                select column_name, data_type, is_nullable, column_default
                from information_schema.columns
                where table_name = :table_name
                order by ordinal_position
                """
            )
            result = await query_db.execute(sql, {'table_name': normalized_table})
            rows = [dict(item) for item in result.mappings().all()]
            if not rows:
                return f'未找到数据表 {normalized_table} 的字段信息'
            return EntityActionBuilder.build_table_schema_summary_with_docs(normalized_table, rows)

        @tool
        async def query_table(
            table_name: str,
            filters: dict[str, Any] | None = None,
            limit: int = 20,
            order_by: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查询表数据。filters 支持等值过滤，limit 最大 100；仅在用户明确要求原始数据、JSON 或表格时传入 include_raw=true。"""
            normalized_table = cls._validate_table_name(table_name, allowed_tables)
            sql, params = cls._build_select_sql(normalized_table, filters, limit, order_by)
            result = await query_db.execute(text(sql), params)
            rows = [dict(item) for item in result.mappings().all()]
            cls._record_query_ui_action(query_db, normalized_table, rows, filters, limit, order_by)
            summary = EntityActionBuilder.build_query_result_summary(normalized_table, rows, filters, order_by, limit)
            if not include_raw:
                return summary
            return (
                f"{summary}\n\n原始数据(JSON):\n"
                f"{EntityActionBuilder.json_dumps({'table': normalized_table, 'rows': rows, 'count': len(rows)})}"
            )

        @tool
        async def insert_table_row(
            table_name: str,
            data: dict[str, Any],
            confirm: bool = False,
        ) -> str:
            """向指定表插入一条记录。data 为列名和值；confirm=false 时可用于生成新增草稿预览；confirm=true 时才会真正执行写入。"""
            normalized_table = cls._validate_table_name(table_name, allowed_tables)
            payload = cls.validate_payload_dict(data, 'data', normalized_table)
            if not payload and confirm:
                raise ServiceException(message='插入数据不能为空')
            if skill.confirm_required == 'Y' and not confirm:
                cls._record_create_ui_action(query_db, normalized_table, payload)
                return EntityActionBuilder.json_dumps({'preview': True, 'action': 'insert', 'table': normalized_table, 'data': payload})

            sql, params = cls._build_insert_sql(normalized_table, payload)
            await query_db.execute(text(sql), params)
            return EntityActionBuilder.json_dumps({'success': True, 'action': 'insert', 'table': normalized_table, 'data': payload})

        @tool
        async def update_table_rows(
            table_name: str,
            filters: dict[str, Any],
            data: dict[str, Any],
            confirm: bool = False,
        ) -> str:
            """更新指定表数据。filters 为等值筛选条件，data 为待更新字段。"""
            normalized_table = cls._validate_table_name(table_name, allowed_tables)
            where_filters = cls.validate_payload_dict(filters, 'filters', normalized_table)
            payload = cls.validate_payload_dict(data, 'data', normalized_table)
            if not where_filters:
                raise ServiceException(message='更新操作必须提供筛选条件')
            if not payload:
                raise ServiceException(message='更新数据不能为空')

            matched_count = await cls.count_rows(query_db, normalized_table, where_filters)
            if skill.confirm_required == 'Y' and not confirm:
                preview_rows = await cls.preview_rows(query_db, normalized_table, where_filters)
                cls._record_update_ui_action(query_db, normalized_table, where_filters, payload, matched_count, preview_rows)
                return EntityActionBuilder.json_dumps(
                    {
                        'preview': True,
                        'action': 'update',
                        'table': normalized_table,
                        'matchedCount': matched_count,
                        'filters': where_filters,
                        'data': payload,
                    }
                )

            sql, params = cls._build_update_sql(normalized_table, where_filters, payload)
            result = await query_db.execute(text(sql), params)
            return EntityActionBuilder.json_dumps(
                {
                    'success': True,
                    'action': 'update',
                    'table': normalized_table,
                    'matchedCount': matched_count,
                    'affectedRows': result.rowcount,
                }
            )

        @tool
        async def delete_table_rows(
            table_name: str,
            filters: dict[str, Any],
            confirm: bool = False,
        ) -> str:
            """删除指定表数据。filters 为等值筛选条件，confirm=true 时才会真正删除。"""
            normalized_table = cls._validate_table_name(table_name, allowed_tables)
            where_filters = cls.validate_payload_dict(filters, 'filters', normalized_table)
            if not where_filters:
                raise ServiceException(message='删除操作必须提供筛选条件')

            matched_count = await cls.count_rows(query_db, normalized_table, where_filters)
            if skill.confirm_required == 'Y' and not confirm:
                preview_rows = await cls.preview_rows(query_db, normalized_table, where_filters)
                cls._record_delete_ui_action(query_db, normalized_table, where_filters, matched_count, preview_rows)
                return EntityActionBuilder.json_dumps(
                    {
                        'preview': True,
                        'action': 'delete',
                        'table': normalized_table,
                        'matchedCount': matched_count,
                        'filters': where_filters,
                    }
                )

            sql, params = cls._build_delete_sql(normalized_table, where_filters)
            result = await query_db.execute(text(sql), params)
            return EntityActionBuilder.json_dumps(
                {
                    'success': True,
                    'action': 'delete',
                    'table': normalized_table,
                    'matchedCount': matched_count,
                    'affectedRows': result.rowcount,
                }
            )

        return [
            list_allowed_tables,
            describe_table,
            query_table,
            insert_table_row,
            update_table_rows,
            delete_table_rows,
        ]

    @classmethod
    async def count_rows(cls, query_db: AsyncSession, table_name: str, filters: dict[str, Any]) -> int:
        where_sql, params = cls._build_where_clause(filters, table_name=table_name)
        sql = f'SELECT COUNT(*) AS total FROM {table_name}{where_sql}'
        result = await query_db.execute(text(sql), params)
        return int(result.scalar() or 0)

    @classmethod
    async def preview_rows(
        cls, query_db: AsyncSession, table_name: str, filters: dict[str, Any], limit: int = 5
    ) -> list[dict[str, Any]]:
        sql, params = cls._build_select_sql(table_name, filters, limit, None)
        result = await query_db.execute(text(sql), params)
        return [dict(item) for item in result.mappings().all()]

    @classmethod
    def validate_payload_dict(
        cls, payload: dict[str, Any] | None, field_name: str, table_name: str | None = None
    ) -> dict[str, Any]:
        if payload is None:
            return {}
        if not isinstance(payload, dict):
            raise ServiceException(message=f'{field_name} 必须是对象')

        validated: dict[str, Any] = {}
        for key, value in payload.items():
            normalized_key = cls._normalize_table_column_name(table_name, str(key)) if table_name else cls._validate_column_name(str(key))
            if table_name and field_name == 'filters':
                normalized_key = cls._normalize_filter_column_by_value(table_name, normalized_key, value)
            if table_name:
                known_columns = cls._get_known_columns(table_name)
                if known_columns and normalized_key not in known_columns:
                    raise ServiceException(message=f'表[{table_name}]不存在字段[{key}]，请使用真实字段名')
            validated[normalized_key] = value
        return validated

    @classmethod
    def _validate_table_name(cls, table_name: str, allowed_tables: list[str]) -> str:
        normalized = (table_name or '').strip()
        if not normalized:
            raise ServiceException(message='缺少数据表名称')
        if not cls._IDENTIFIER_PATTERN.match(normalized):
            raise ServiceException(message='非法的数据表名称')
        if normalized not in allowed_tables:
            raise ServiceException(message=f'数据表[{normalized}]不在当前技能允许范围内')
        if not EntityMetaRegistry.find_entity_meta(normalized):
            raise ServiceException(message=f'实体[{normalized}]尚未接入当前 AI 运行时')
        return normalized

    @classmethod
    def _validate_column_name(cls, column_name: str) -> str:
        normalized = (column_name or '').strip()
        if not normalized or not cls._IDENTIFIER_PATTERN.match(normalized):
            raise ServiceException(message=f'非法的列名: {column_name}')
        return normalized

    @classmethod
    def _normalize_table_column_name(cls, table_name: str | None, column_name: str) -> str:
        normalized = cls._validate_column_name(column_name)
        if not table_name:
            return normalized
        entity_meta = EntityMetaRegistry.find_entity_meta(table_name) or {}
        aliases = entity_meta.get('column_aliases', {})
        if normalized in aliases:
            return aliases[normalized]
        snake_name = SnakeCaseUtil.camel_to_snake(normalized)
        if snake_name in aliases:
            return aliases[snake_name]
        known_columns = cls._get_known_columns(table_name)
        if normalized in known_columns:
            return normalized
        if snake_name in known_columns:
            return snake_name
        return normalized

    @classmethod
    def _get_known_columns(cls, table_name: str) -> set[str]:
        entity_meta = EntityMetaRegistry.find_entity_meta(table_name) or {}
        known_columns = set(entity_meta.get('column_labels', {}).keys())
        known_columns.update(item.get('column_name') for item in TableDocLoader.get_markdown_table_columns(table_name))

        primary_key = entity_meta.get('primary_key')
        if primary_key:
            known_columns.add(primary_key)

        query_ui = entity_meta.get('query_ui', {})
        known_columns.update(query_ui.get('route_query_mapping', {}).keys())

        create_ui = entity_meta.get('create_ui', {})
        for field in create_ui.get('form_schema', []):
            prop = field.get('prop')
            if prop:
                known_columns.add(SnakeCaseUtil.camel_to_snake(prop))
        for field in create_ui.get('summary_fields', []):
            known_columns.add(SnakeCaseUtil.camel_to_snake(field))
        return {column for column in known_columns if column}

    @classmethod
    def _normalize_filter_column_by_value(cls, table_name: str, column_name: str, value: Any) -> str:
        entity_meta = EntityMetaRegistry.find_entity_meta(table_name) or {}
        primary_key = entity_meta.get('primary_key')
        if column_name != primary_key:
            return column_name
        if isinstance(value, str) and value.strip() and not value.strip().isdigit():
            identifier_columns = entity_meta.get('identifier_columns', [])
            if identifier_columns:
                return identifier_columns[0]
        return column_name

    @classmethod
    def _build_where_clause(
        cls, filters: dict[str, Any] | None, param_prefix: str = 'w', table_name: str | None = None
    ) -> tuple[str, dict[str, Any]]:
        validated_filters = cls.validate_payload_dict(filters, 'filters', table_name)
        if not validated_filters:
            return '', {}
        fragments: list[str] = []
        params: dict[str, Any] = {}
        for index, (column_name, value) in enumerate(validated_filters.items()):
            param_name = f'{param_prefix}_{index}'
            if value is None:
                fragments.append(f'{column_name} IS NULL')
            else:
                fragments.append(f'{column_name} = :{param_name}')
                params[param_name] = value
        return f" WHERE {' AND '.join(fragments)}", params

    @classmethod
    def _build_select_sql(
        cls, table_name: str, filters: dict[str, Any] | None, limit: int, order_by: str | None
    ) -> tuple[str, dict[str, Any]]:
        safe_limit = max(1, min(int(limit or 20), 100))
        where_sql, params = cls._build_where_clause(filters, table_name=table_name)
        sql = f'SELECT * FROM {table_name}{where_sql}'
        if order_by:
            order_sql = cls._build_order_by_clause(order_by)
            if order_sql:
                sql += f' ORDER BY {order_sql}'
        sql += ' LIMIT :limit_value'
        params['limit_value'] = safe_limit
        return sql, params

    @classmethod
    def _build_insert_sql(cls, table_name: str, data: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        columns = list(data.keys())
        values_sql = ', '.join(f':v_{index}' for index, _ in enumerate(columns))
        params = {f'v_{index}': data[column] for index, column in enumerate(columns)}
        sql = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({values_sql})"
        return sql, params

    @classmethod
    def _build_update_sql(
        cls, table_name: str, filters: dict[str, Any], data: dict[str, Any]
    ) -> tuple[str, dict[str, Any]]:
        set_fragments: list[str] = []
        params: dict[str, Any] = {}
        for index, (column_name, value) in enumerate(data.items()):
            param_name = f's_{index}'
            set_fragments.append(f'{column_name} = :{param_name}')
            params[param_name] = value
        where_sql, where_params = cls._build_where_clause(filters, param_prefix='w', table_name=table_name)
        params.update(where_params)
        sql = f"UPDATE {table_name} SET {', '.join(set_fragments)}{where_sql}"
        return sql, params

    @classmethod
    def _build_delete_sql(cls, table_name: str, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        where_sql, params = cls._build_where_clause(filters, table_name=table_name)
        sql = f'DELETE FROM {table_name}{where_sql}'
        return sql, params

    @classmethod
    def _build_order_by_clause(cls, order_by: str) -> str:
        parts: list[str] = []
        for raw_segment in order_by.split(','):
            segment = raw_segment.strip()
            if not segment:
                continue
            if not cls._ORDER_BY_PATTERN.match(segment):
                raise ServiceException(message=f'非法的排序字段: {segment}')
            tokens = segment.split()
            column_name = cls._validate_column_name(tokens[0])
            direction = tokens[1].upper() if len(tokens) > 1 else 'ASC'
            parts.append(f'{column_name} {direction}')
        return ', '.join(parts)

    @classmethod
    def _record_query_ui_action(
        cls,
        query_db: AsyncSession,
        table_name: str,
        rows: list[dict[str, Any]],
        filters: dict[str, Any] | None,
        limit: int,
        order_by: str | None,
    ) -> None:
        if not EntityMetaRegistry.find_entity_meta(table_name):
            return
        ui_actions = query_db.info.setdefault('ai_ui_actions', [])
        ui_actions.append(EntityActionBuilder.build_query_action(table_name, rows, filters, limit, order_by))

    @classmethod
    def _record_create_ui_action(cls, query_db: AsyncSession, table_name: str, payload: dict[str, Any]) -> None:
        if not EntityMetaRegistry.find_entity_meta(table_name):
            return
        ui_actions = query_db.info.setdefault('ai_ui_actions', [])
        ui_actions.append(EntityActionBuilder.build_create_action(table_name, payload))

    @classmethod
    def _record_update_ui_action(
        cls,
        query_db: AsyncSession,
        table_name: str,
        filters: dict[str, Any],
        payload: dict[str, Any],
        matched_count: int,
        preview_rows: list[dict[str, Any]],
    ) -> None:
        if not EntityMetaRegistry.find_entity_meta(table_name):
            return
        ui_actions = query_db.info.setdefault('ai_ui_actions', [])
        ui_actions.append(EntityActionBuilder.build_update_action(table_name, filters, payload, matched_count, preview_rows))

    @classmethod
    def _record_delete_ui_action(
        cls,
        query_db: AsyncSession,
        table_name: str,
        filters: dict[str, Any],
        matched_count: int,
        preview_rows: list[dict[str, Any]],
    ) -> None:
        if not EntityMetaRegistry.find_entity_meta(table_name):
            return
        ui_actions = query_db.info.setdefault('ai_ui_actions', [])
        ui_actions.append(EntityActionBuilder.build_delete_action(table_name, filters, matched_count, preview_rows))
