import json
import re
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_ai.entity.vo.ai_skill_vo import AiSkillModel

from .entity_action_builder import EntityActionBuilder
from .entity_meta_registry import EntityMetaRegistry
from .sql_tool_service import SqlToolService


class EntityActionRuntimeService:
    SUPPORTED_SKILL_CODE = 'db_assistant'

    @classmethod
    def parse_allowed_tables(cls, allowed_tables: str | None) -> list[str]:
        configured_tables: list[str] = []
        if allowed_tables:
            raw = allowed_tables.strip()
            if raw:
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, list):
                        configured_tables = [item.strip() for item in parsed if isinstance(item, str) and item.strip()]
                except json.JSONDecodeError:
                    configured_tables = [item.strip() for item in re.split(r'[\n,，]+', raw) if item and item.strip()]

        supported_tables = set(EntityMetaRegistry.list_entity_tables())
        if not configured_tables:
            return []
        return [table_name for table_name in configured_tables if table_name in supported_tables]

    @classmethod
    def build_skill_prompt(cls, skill: AiSkillModel) -> str:
        allowed_tables = ', '.join(cls.parse_allowed_tables(skill.allowed_tables))
        base_lines = [
            f'当前启用技能: {skill.skill_name}({skill.skill_code})。',
            skill.description or '该技能可用于合同模块的数据查询与维护。',
            f'当前已接入运行时的表: {allowed_tables or "未配置"}。',
            '如果用户要求查库或修改数据，优先使用工具，不要凭空编造结果。',
            '执行 update/delete 前必须核对筛选条件，避免影响过多记录。',
            '对于新增类需求，先整理出拟新增的数据草稿，再等待用户确认，不要在未确认时直接写库。',
            '当用户要求新增、创建、录入、生成新增草稿时，如果目标表明确，优先调用 insert_table_row 且 confirm=false 来生成草稿预览和前端操作按钮。',
            '当用户要求修改、更新、编辑合同数据时，如果目标表明确，优先调用 update_table_rows 且 confirm=false 来生成修改预览和前端操作按钮。',
            '当用户要求删除合同数据时，如果目标表明确，优先调用 delete_table_rows 且 confirm=false 来生成删除预览和前端操作按钮。',
            '注意区分主键ID和业务编号：合同模块的主键字段通常是整数 id，合同编号应优先使用 contract_no 过滤。',
            '查询类工具返回结果后，先理解结果，再用自然语言给出结论。',
            '默认使用简洁文本回答，不要输出 Markdown 表格，也不要把工具返回的 JSON 原样贴给用户。',
            '除非用户明确要求原始数据、完整字段、JSON 或表格，否则只总结数量、关键字段、状态、时间等重点信息。',
        ]
        if skill.confirm_required == 'Y':
            base_lines.append('insert/update/delete 工具默认需要确认；未确认时先返回预览。')
        if skill.trigger_hint:
            base_lines.append(f'触发提示: {skill.trigger_hint}')
        return '\n'.join(base_lines)

    @classmethod
    def build_tools(cls, query_db: AsyncSession, skill: AiSkillModel) -> list[Any]:
        if skill.skill_code != cls.SUPPORTED_SKILL_CODE:
            return []
        allowed_tables = cls.parse_allowed_tables(skill.allowed_tables)
        if not allowed_tables:
            raise ServiceException(message='当前技能未接入任何可执行的实体运行时表')
        return SqlToolService.build_tools(query_db, skill, allowed_tables)

    @classmethod
    def get_entity_meta(cls, table_name: str) -> dict[str, Any]:
        return EntityMetaRegistry.get_entity_meta(table_name)

    @classmethod
    def find_entity_meta(cls, table_name: str) -> dict[str, Any] | None:
        return EntityMetaRegistry.find_entity_meta(table_name)

    @classmethod
    def build_query_action(
        cls,
        table_name: str,
        rows: list[dict[str, Any]],
        filters: dict[str, Any] | None,
        limit: int,
        order_by: str | None,
    ) -> dict[str, Any]:
        return EntityActionBuilder.build_query_action(table_name, rows, filters, limit, order_by)

    @classmethod
    def build_create_action(cls, table_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        return EntityActionBuilder.build_create_action(table_name, payload)

    @classmethod
    def build_update_action(
        cls,
        table_name: str,
        filters: dict[str, Any],
        payload: dict[str, Any],
        matched_count: int,
        preview_rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return EntityActionBuilder.build_update_action(table_name, filters, payload, matched_count, preview_rows)

    @classmethod
    def build_delete_action(
        cls,
        table_name: str,
        filters: dict[str, Any],
        matched_count: int,
        preview_rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return EntityActionBuilder.build_delete_action(table_name, filters, matched_count, preview_rows)

    @classmethod
    def build_update_action_from_query_action(cls, action: dict[str, Any] | None) -> dict[str, Any] | None:
        return EntityActionBuilder.build_update_action_from_query_action(action)

    @classmethod
    def validate_payload_dict(
        cls, payload: dict[str, Any] | None, field_name: str, table_name: str | None = None
    ) -> dict[str, Any]:
        return SqlToolService.validate_payload_dict(payload, field_name, table_name)

    @classmethod
    async def count_rows(cls, query_db: AsyncSession, table_name: str, filters: dict[str, Any]) -> int:
        return await SqlToolService.count_rows(query_db, table_name, filters)

    @classmethod
    async def preview_rows(
        cls, query_db: AsyncSession, table_name: str, filters: dict[str, Any], limit: int = 5
    ) -> list[dict[str, Any]]:
        return await SqlToolService.preview_rows(query_db, table_name, filters, limit)
