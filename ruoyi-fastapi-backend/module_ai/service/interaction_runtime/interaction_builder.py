from __future__ import annotations

from copy import deepcopy
from typing import Any


class InteractionBuilder:
    _PRIORITY_TYPES = (
        'contract_domain_query_prompt',
        'entity_delete_preview',
        'entity_create_preview',
        'entity_update_preview',
        'workflow_contract_export',
        'workflow_contract_pdf_import',
        'workflow_contract_excel_import',
    )

    @classmethod
    def build_from_ui_actions(cls, ui_actions: list[dict[str, Any]] | None) -> dict[str, Any] | None:
        if not isinstance(ui_actions, list) or not ui_actions:
            return None

        actions = [item for item in ui_actions if isinstance(item, dict)]
        if not actions:
            return None

        for action_type in cls._PRIORITY_TYPES:
            matched_action = next((item for item in actions if item.get('type') == action_type), None)
            if not matched_action:
                continue
            interaction = cls._build_from_action(matched_action)
            if interaction:
                return interaction

        return None

    @classmethod
    def _build_from_action(cls, action: dict[str, Any]) -> dict[str, Any] | None:
        action_type = str(action.get('type') or '').strip()
        if action_type == 'contract_domain_query_prompt':
            return cls._build_contract_query_prompt(action)
        if action_type == 'entity_delete_preview':
            return cls._build_delete_approval(action)
        if action_type == 'entity_create_preview':
            return cls._build_create_form(action)
        if action_type == 'entity_update_preview':
            return cls._build_update_preview(action)
        if action_type == 'workflow_contract_export':
            return cls._build_contract_export_select(action)
        if action_type in {'workflow_contract_pdf_import', 'workflow_contract_excel_import'}:
            return cls._build_import_approval(action)
        return None

    @classmethod
    def _build_contract_query_prompt(cls, action: dict[str, Any]) -> dict[str, Any]:
        query_fields = deepcopy(action.get('queryFields') or [])
        options = []
        for field in query_fields:
            prop = field.get('prop')
            if not prop:
                continue
            options.append(
                {
                    'label': field.get('label') or prop,
                    'value': prop,
                    'description': field.get('placeholder') or f'按{field.get("label") or prop}筛选合同数据',
                    'actionMode': 'contract-query-field-select',
                    'sourceActionId': action.get('id'),
                    'actionOverrides': {'selectedQueryField': deepcopy(field)},
                }
            )

        return {
            'type': 'select',
            'title': action.get('title') or '合同数据查询',
            'message': action.get('summaryText') or '请选择要用于查询合同的字段。',
            'riskLevel': 'low',
            'defaultValue': options[0]['value'] if options else None,
            'queryFields': query_fields,
            'querySourceActionId': action.get('id'),
            'selectConfirmLabel': '确认选择',
            'options': options,
        }

    @classmethod
    def _build_delete_approval(cls, action: dict[str, Any]) -> dict[str, Any]:
        matched_count = int(action.get('matchedCount') or 0)
        entity_title = str(action.get('entityTitle') or '数据')
        options = cls._build_action_options(
            action,
            include_dialog=True,
            include_direct_submit=True,
            include_page=True,
        )
        return {
            'type': 'approval',
            'title': action.get('title') or f'{entity_title}删除确认',
            'message': action.get('summaryText') or f'即将删除 {matched_count or 1} 条{entity_title}记录，请确认是否继续。',
            'riskLevel': 'high' if matched_count > 1 else 'medium',
            'summaryItems': [
                {'label': '操作对象', 'value': entity_title},
                {'label': '影响记录', 'value': matched_count or len(action.get('previewRows') or []) or 1},
            ],
            'tableColumns': deepcopy(action.get('tableColumns') or []),
            'previewRows': deepcopy((action.get('previewRows') or [])[:5]),
            'options': options,
        }

    @classmethod
    def _build_create_form(cls, action: dict[str, Any]) -> dict[str, Any]:
        options = cls._build_action_options(
            action,
            include_dialog=False,
            include_direct_submit=False,
            include_page=True,
        )
        form_schema = deepcopy(action.get('formSchema') or [])
        draft_data = deepcopy(action.get('draftData') or {})
        submit_label = action.get('directSubmitLabel') or '确认新增'
        return {
            'type': 'form',
            'title': action.get('title') or '新增草稿确认',
            'message': '请确认或补充以下字段，确认后将直接提交新增。',
            'riskLevel': 'low',
            'schema': form_schema,
            'values': draft_data,
            'submitLabel': submit_label,
            'submitActionMode': 'direct-submit',
            'submitSourceActionId': action.get('id'),
            'summaryFields': deepcopy(action.get('summaryFields') or []),
            'options': options,
        }

    @classmethod
    def _build_update_preview(cls, action: dict[str, Any]) -> dict[str, Any]:
        matched_count = int(action.get('matchedCount') or 0)
        entity_title = str(action.get('entityTitle') or '数据')
        options = cls._build_action_options(
            action,
            include_dialog=True,
            include_direct_submit=bool(action.get('directSubmitLabel')),
            include_page=True,
            include_edit=True,
        )
        return {
            'type': 'preview',
            'title': action.get('title') or f'{entity_title}修改预览',
            'message': action.get('summaryText') or f'已生成 {entity_title}修改草稿，请先确认影响范围和待更新字段。',
            'riskLevel': 'medium' if matched_count > 1 else 'low',
            'summaryItems': [
                {'label': '操作对象', 'value': entity_title},
                {'label': '匹配记录', 'value': matched_count or len(action.get('previewRows') or []) or 1},
            ],
            'summaryFields': deepcopy(action.get('summaryFields') or []),
            'draftData': deepcopy(action.get('draftData') or {}),
            'tableColumns': deepcopy(action.get('tableColumns') or []),
            'previewRows': deepcopy((action.get('previewRows') or [])[:5]),
            'options': options,
        }

    @classmethod
    def _build_contract_export_select(cls, action: dict[str, Any]) -> dict[str, Any]:
        return {
            'type': 'select',
            'title': '选择合同导出范围',
            'message': action.get('summaryText') or '请选择你希望执行的合同导出范围。',
            'riskLevel': 'medium',
            'defaultValue': 'all',
            'options': [
                {
                    'label': '导出全部合同',
                    'value': 'all',
                    'description': '直接导出全部合同 Excel 文件。',
                    'actionMode': 'contract-export',
                    'sourceActionId': action.get('id'),
                    'actionOverrides': {'exportPayload': {'exportScope': 'all'}},
                },
                {
                    'label': '导出当前页',
                    'value': 'page',
                    'description': '直接导出默认分页范围的合同 Excel 文件。',
                    'actionMode': 'contract-export',
                    'sourceActionId': action.get('id'),
                    'actionOverrides': {
                        'exportPayload': {
                            'exportScope': 'page',
                            'pageNum': 1,
                            'pageSize': 10,
                        }
                    },
                },
                {
                    'label': '暂不导出',
                    'value': 'dismiss',
                    'description': '关闭本次导出选择，稍后再决定是否导出。',
                    'actionMode': 'dismiss',
                    'sourceActionId': action.get('id'),
                },
            ],
        }

    @classmethod
    def _build_import_approval(cls, action: dict[str, Any]) -> dict[str, Any]:
        options = cls._build_action_options(
            action,
            include_dialog=True,
            include_direct_submit=False,
            include_page=True,
        )
        return {
            'type': 'approval',
            'title': action.get('title') or '确认打开导入流程',
            'message': action.get('summaryText') or '是否继续打开合同导入弹窗？',
            'riskLevel': 'low',
            'options': options,
        }

    @classmethod
    def _build_action_options(
        cls,
        action: dict[str, Any],
        *,
        include_dialog: bool = False,
        include_direct_submit: bool = False,
        include_page: bool = False,
        include_edit: bool = False,
    ) -> list[dict[str, Any]]:
        options: list[dict[str, Any]] = []
        source_action_id = action.get('id')

        if include_direct_submit and action.get('directSubmitLabel'):
            options.append(
                {
                    'label': action.get('directSubmitLabel'),
                    'value': 'direct-submit',
                    'actionMode': 'direct-submit',
                    'sourceActionId': source_action_id,
                }
            )

        if include_edit and action.get('editDialogLabel'):
            options.append(
                {
                    'label': action.get('editDialogLabel'),
                    'value': 'edit-submit',
                    'actionMode': 'edit-submit',
                    'sourceActionId': source_action_id,
                }
            )

        if include_dialog and action.get('openDialogLabel'):
            options.append(
                {
                    'label': action.get('openDialogLabel'),
                    'value': 'dialog',
                    'actionMode': 'dialog',
                    'sourceActionId': source_action_id,
                }
            )

        if include_page and action.get('openPageLabel') and action.get('routePath'):
            options.append(
                {
                    'label': action.get('openPageLabel'),
                    'value': 'page',
                    'actionMode': 'page',
                    'sourceActionId': source_action_id,
                }
            )

        return options
