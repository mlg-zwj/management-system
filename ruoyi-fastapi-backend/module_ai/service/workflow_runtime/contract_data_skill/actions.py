from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from module_ai.service.entity_runtime.entity_action_builder import EntityActionBuilder
from module_ai.service.entity_runtime.entity_meta_registry import EntityMetaRegistry
from utils.common_util import CamelCaseUtil

_CONTRACT_COLUMNS = EntityMetaRegistry.get_entity_meta('contract').get('query_ui', {}).get('table_columns', [])

_PROJECT_COLUMNS = [
    {'prop': 'projectNo', 'label': '项目编号', 'tableMinWidth': 180},
    {'prop': 'projectName', 'label': '项目名称', 'tableMinWidth': 220, 'showOverflowTooltip': True},
    {'prop': 'projectType', 'label': '项目类型', 'tableMinWidth': 120},
    {'prop': 'status', 'label': '项目状态', 'tableMinWidth': 120},
    {'prop': 'startDate', 'label': '开始日期', 'tableMinWidth': 120, 'component': 'date'},
    {'prop': 'endDate', 'label': '计划完成', 'tableMinWidth': 120, 'component': 'date'},
]

_CHANGE_COLUMNS = [
    {'prop': 'changeType', 'label': '变更类型', 'tableMinWidth': 120},
    {'prop': 'changeReason', 'label': '变更原因', 'tableMinWidth': 240, 'showOverflowTooltip': True},
    {'prop': 'changeAmount', 'label': '变更金额', 'tableMinWidth': 120},
    {'prop': 'changeDate', 'label': '变更日期', 'tableMinWidth': 120, 'component': 'date'},
    {'prop': 'projectNo', 'label': '项目编号', 'tableMinWidth': 160},
    {'prop': 'createdByName', 'label': '创建人', 'tableMinWidth': 120},
]

_PAYMENT_PLAN_COLUMNS = [
    {'prop': 'stageOrder', 'label': '阶段顺序', 'tableMinWidth': 90},
    {'prop': 'paymentStage', 'label': '付款阶段', 'tableMinWidth': 140},
    {'prop': 'paymentRatio', 'label': '付款比例', 'tableMinWidth': 100},
    {'prop': 'paymentAmount', 'label': '付款金额', 'tableMinWidth': 120},
    {'prop': 'paymentTrigger', 'label': '触发节点', 'tableMinWidth': 140},
    {'prop': 'paymentCondition', 'label': '付款条件', 'tableMinWidth': 220, 'showOverflowTooltip': True},
]

_PAYMENT_RECORD_COLUMNS = [
    {'prop': 'paymentNo', 'label': '付款单号', 'tableMinWidth': 150},
    {'prop': 'paymentAmount', 'label': '付款金额', 'tableMinWidth': 120},
    {'prop': 'paymentDate', 'label': '付款日期', 'tableMinWidth': 120, 'component': 'date'},
    {'prop': 'paymentMethod', 'label': '付款方式', 'tableMinWidth': 120},
    {'prop': 'paymentTerm', 'label': '账期(月)', 'tableMinWidth': 100},
    {'prop': 'status', 'label': '状态', 'tableMinWidth': 100},
]

_MOLD_COLUMNS = [
    {'prop': 'moldNo', 'label': '模具编号', 'tableMinWidth': 180},
    {'prop': 'moldName', 'label': '模具名称', 'tableMinWidth': 220, 'showOverflowTooltip': True},
    {'prop': 'projectNo', 'label': '项目编号', 'tableMinWidth': 150},
    {'prop': 'status', 'label': '模具状态', 'tableMinWidth': 120},
    {'prop': 'quantity', 'label': '数量', 'tableMinWidth': 90},
    {'prop': 'completedQuantity', 'label': '完成数量', 'tableMinWidth': 100},
]

_PART_COLUMNS = [
    {'prop': 'partNo', 'label': '零件编号', 'tableMinWidth': 180},
    {'prop': 'partName', 'label': '零件名称', 'tableMinWidth': 220, 'showOverflowTooltip': True},
    {'prop': 'moldNo', 'label': '模具编号', 'tableMinWidth': 150},
    {'prop': 'category', 'label': '零件类别', 'tableMinWidth': 120},
    {'prop': 'status', 'label': '零件状态', 'tableMinWidth': 120},
    {'prop': 'quantity', 'label': '需求数量', 'tableMinWidth': 100},
]

_PROGRESS_COLUMNS = [
    {'prop': 'contractNo', 'label': '合同编号', 'tableMinWidth': 180},
    {'prop': 'projectCount', 'label': '项目数', 'tableMinWidth': 90},
    {'prop': 'completedProjects', 'label': '已完成项目', 'tableMinWidth': 100},
    {'prop': 'moldCount', 'label': '模具数', 'tableMinWidth': 90},
    {'prop': 'completedMolds', 'label': '已完成模具', 'tableMinWidth': 100},
    {'prop': 'partCount', 'label': '零件数', 'tableMinWidth': 90},
    {'prop': 'completedParts', 'label': '已完成零件', 'tableMinWidth': 100},
    {'prop': 'progress', 'label': '综合进度(%)', 'tableMinWidth': 110},
]


def record_ui_action(query_db: AsyncSession, action: dict[str, Any] | None) -> None:
    if isinstance(action, dict):
        query_db.info.setdefault('ai_ui_actions', []).append(action)


def _to_jsonable(value: Any) -> Any:
    return EntityActionBuilder.to_jsonable(value)


def build_contract_management_action(
    title: str = '打开合同管理',
    summary_text: str = '已为你定位到合同管理页，可继续按合同编号、名称或状态筛选。',
    route_query: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        'id': 'contract_domain_management_entry',
        'type': 'contract_domain_page_entry',
        'actionKind': 'page',
        'title': title,
        'routeTitle': '合同管理',
        'routePath': '/data/contract',
        'routeQuery': _to_jsonable({'fromAi': '1', **(route_query or {})}),
        'openPageLabel': '打开合同管理',
        'summaryText': summary_text,
    }


def build_contract_detail_action(
    contract_row: dict[str, Any],
    title: str = '查看合同详情',
    summary_text: str | None = None,
    tab: str | None = None,
    open_dialog_label: str = '弹窗查看合同',
) -> dict[str, Any]:
    route_path, route_query, open_page_label = _resolve_contract_route(contract_row, tab)
    preview_rows = _to_jsonable(CamelCaseUtil.transform_result([contract_row]))
    contract_id = contract_row.get('id')
    contract_no = contract_row.get('contract_no')
    return {
        'id': f'contract_domain_detail_{contract_id or contract_no or "contract"}',
        'type': 'contract_domain_query_result',
        'actionKind': 'query',
        'title': title,
        'entityTitle': '合同',
        'routeTitle': '合同详情' if contract_id else '合同管理',
        'routePath': route_path,
        'routeQuery': _to_jsonable(route_query),
        'openPageLabel': open_page_label,
        'openDialogLabel': open_dialog_label,
        'tableName': 'contract',
        'returnedCount': 1,
        'filters': _to_jsonable({'id': contract_id} if contract_id is not None else {'contract_no': contract_no}),
        'summaryText': summary_text or '已定位到对应合同，可打开详情页继续查看合同域信息。',
        'tableColumns': _to_jsonable(_CONTRACT_COLUMNS),
        'previewRows': preview_rows,
    }


def build_contract_tab_query_action(
    contract_row: dict[str, Any],
    title: str,
    summary_text: str,
    preview_rows: list[dict[str, Any]],
    table_columns: list[dict[str, Any]],
    tab: str,
    fetch_config: dict[str, Any] | None = None,
    route_title: str = '合同详情',
    open_page_label: str = '打开合同详情',
    open_dialog_label: str = '弹窗查看结果',
    table_name: str | None = None,
) -> dict[str, Any]:
    route_path, route_query, default_open_page_label = _resolve_contract_route(contract_row, tab)
    return build_query_result_action(
        title=title,
        summary_text=summary_text,
        preview_rows=preview_rows,
        table_columns=table_columns,
        route_path=route_path,
        route_title=route_title,
        route_query=route_query,
        open_page_label=open_page_label or default_open_page_label,
        open_dialog_label=open_dialog_label,
        fetch_config=fetch_config,
        table_name=table_name,
    )


def build_query_result_action(
    title: str,
    summary_text: str,
    preview_rows: list[dict[str, Any]],
    table_columns: list[dict[str, Any]],
    route_path: str,
    route_title: str,
    route_query: dict[str, Any] | None = None,
    open_page_label: str = '打开详情页',
    open_dialog_label: str = '弹窗查看结果',
    fetch_config: dict[str, Any] | None = None,
    table_name: str | None = None,
) -> dict[str, Any]:
    preview_rows_camel = _to_jsonable(CamelCaseUtil.transform_result(preview_rows))
    return {
        'id': f'contract_domain_{title}',
        'type': 'contract_domain_query_result',
        'actionKind': 'query',
        'title': title,
        'routeTitle': route_title,
        'routePath': route_path,
        'routeQuery': _to_jsonable(route_query or {}),
        'openPageLabel': open_page_label,
        'openDialogLabel': open_dialog_label,
        'tableName': table_name,
        'returnedCount': len(preview_rows_camel),
        'summaryText': summary_text,
        'tableColumns': _to_jsonable(table_columns),
        'previewRows': preview_rows_camel,
        'fetchConfig': _to_jsonable(fetch_config),
    }


def build_contract_query_prompt_action(
    title: str = '合同数据查询',
    summary_text: str = '请先选择查询字段，再输入对应的查询值，确认后即可查看合同结果。',
) -> dict[str, Any]:
    supported_fields = []
    for column in _CONTRACT_COLUMNS:
        prop = column.get('prop')
        if prop not in {'contractNo', 'contractName', 'supplierName', 'status'}:
            continue
        supported_fields.append(
            {
                'prop': prop,
                'label': column.get('label') or prop,
                'component': 'select' if prop == 'status' else 'input',
                'required': True,
                'options': _to_jsonable(column.get('options') or []),
                'placeholder': (
                    f"请选择{column.get('label') or prop}"
                    if prop == 'status'
                    else f"请输入{column.get('label') or prop}"
                ),
            }
        )

    return {
        'id': 'contract_domain_query_prompt',
        'type': 'contract_domain_query_prompt',
        'actionKind': 'query',
        'title': title,
        'entityTitle': '合同',
        'routeTitle': '合同管理',
        'routePath': '/data/contract',
        'routeQuery': _to_jsonable({'fromAi': '1'}),
        'openDialogLabel': '弹窗查看结果',
        'tableName': 'contract',
        'summaryText': summary_text,
        'tableColumns': _to_jsonable(_CONTRACT_COLUMNS),
        'queryFields': supported_fields,
        'fetchConfig': _to_jsonable(
            {
                'url': '/system/contract/list',
                'method': 'get',
                'params': {
                    'pageNum': 1,
                    'pageSize': 10,
                },
                'rowsPath': 'rows',
                'totalPath': 'total',
            }
        ),
        'previewRows': [],
    }


def contract_columns() -> list[dict[str, Any]]:
    return _CONTRACT_COLUMNS


def project_columns() -> list[dict[str, Any]]:
    return _PROJECT_COLUMNS


def change_columns() -> list[dict[str, Any]]:
    return _CHANGE_COLUMNS


def payment_plan_columns() -> list[dict[str, Any]]:
    return _PAYMENT_PLAN_COLUMNS


def payment_record_columns() -> list[dict[str, Any]]:
    return _PAYMENT_RECORD_COLUMNS


def mold_columns() -> list[dict[str, Any]]:
    return _MOLD_COLUMNS


def part_columns() -> list[dict[str, Any]]:
    return _PART_COLUMNS


def progress_columns() -> list[dict[str, Any]]:
    return _PROGRESS_COLUMNS


def _resolve_contract_route(contract_row: dict[str, Any], tab: str | None) -> tuple[str, dict[str, Any], str]:
    contract_id = contract_row.get('id')
    contract_no = contract_row.get('contract_no')
    if contract_id is not None:
        route_query = {'fromAi': '1'}
        if tab:
            route_query['tab'] = tab
        if contract_no:
            route_query['contractNo'] = contract_no
        return f'/system/contract-detail/index/{contract_id}', route_query, '打开合同详情'
    if contract_no:
        return '/data/contract', {'fromAi': '1', 'contractNo': contract_no}, '打开合同管理'
    return '/data/contract', {'fromAi': '1'}, '打开合同管理'
