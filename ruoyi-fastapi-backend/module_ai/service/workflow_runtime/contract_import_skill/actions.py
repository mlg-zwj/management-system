def build_fallback_ui_actions(user_message: str, attachment_paths: list[str] | None = None) -> list[dict]:
    message = (user_message or '').strip()
    attachment_kind = _detect_attachment_kind(attachment_paths)

    if _looks_like_export_intent(message):
        return [_build_contract_export_action()]

    if _looks_like_excel_import_intent(message) or attachment_kind == 'excel':
        return [_build_excel_import_action()]

    if _looks_like_pdf_import_intent(message) or attachment_kind == 'pdf':
        return [_build_pdf_import_action()]

    if _looks_like_import_intent(message) or attachment_kind in {'contract_document', 'other_attachment'}:
        return [_build_generic_import_action(attachment_kind)]

    return [_build_contract_page_action('合同导入入口', '已为你定位到合同管理页，可继续选择 PDF 导入或 Excel 导入。')]


def _looks_like_pdf_import_intent(message: str) -> bool:
    tokens = (
        '上传合同pdf',
        '导入合同pdf',
        '合同pdf',
        '上传pdf合同',
        '解析合同pdf',
        '上传合同pdf文件',
        '导入pdf合同',
        '上传合同 pdf',
        '导入合同 pdf',
        '合同pdf导入',
    )
    normalized = message.lower().replace(' ', '')
    return any(token in normalized for token in tokens) or ('合同' in message and 'pdf' in normalized)


def _looks_like_excel_import_intent(message: str) -> bool:
    normalized = message.lower().replace(' ', '')
    excel_tokens = ('excel', 'xlsx', 'xls', '表格')
    return '合同' in message and any(token in normalized for token in excel_tokens) and any(
        token in message for token in ('导入', '上传', '预览', '确认')
    )


def _looks_like_import_intent(message: str) -> bool:
    if not message:
        return False
    normalized = message.lower().replace(' ', '')
    import_tokens = (
        '导入',
        '上传',
        '解析',
        '识别',
        '抽取',
        '入库',
        '预览',
        '确认导入',
        '继续导入',
        '开始导入',
    )
    contract_tokens = ('合同', 'contract')
    return any(token in normalized for token in import_tokens) and any(token in normalized for token in contract_tokens)


def _looks_like_export_intent(message: str) -> bool:
    return '合同' in message and '导出' in message


def _build_pdf_import_action() -> dict:
    return {
        'id': 'contract_pdf_import_workflow',
        'type': 'workflow_contract_pdf_import',
        'actionKind': 'workflow',
        'title': '合同PDF导入',
        'workflowKey': 'contract_pdf_import',
        'routeTitle': '合同管理',
        'routePath': '/data/contract',
        'routeQuery': {'fromAi': '1'},
        'openDialogLabel': '打开导入弹窗',
        'summaryText': '将在当前对话中打开合同 PDF 导入弹窗，处理完成后会在 AI 对话中反馈导入结果。',
    }


def _build_contract_export_action() -> dict:
    return {
        'id': 'contract_export_workflow',
        'type': 'workflow_contract_export',
        'actionKind': 'workflow',
        'title': '合同Excel导出',
        'workflowKey': 'contract_export',
        'routeTitle': '合同管理',
        'routePath': '/data/contract',
        'routeQuery': {'fromAi': '1', 'workflow': 'contractExport', 'exportScope': 'all'},
        'openPageLabel': '导出合同Excel',
        'summaryText': '将在合同管理页自动开始导出当前条件下的合同 Excel 文件；如需更换范围，可在页面内改用按页或选中导出。',
    }


def _build_generic_import_action(attachment_kind: str | None) -> dict:
    if attachment_kind == 'pdf':
        return _build_pdf_import_action()
    if attachment_kind == 'excel':
        return _build_excel_import_action()
    return _build_contract_page_action(
        '合同导入入口',
        '已为你定位到合同管理页，可继续选择 PDF 导入或 Excel 导入完成后续流程。',
        workflow='contractImport',
    )


def _build_excel_import_action() -> dict:
    return {
        'id': 'contract_excel_import_workflow',
        'type': 'workflow_contract_excel_import',
        'actionKind': 'workflow',
        'title': '合同Excel导入',
        'workflowKey': 'contract_excel_import',
        'routeTitle': '合同管理',
        'routePath': '/data/contract',
        'routeQuery': {'fromAi': '1'},
        'openDialogLabel': '打开导入弹窗',
        'summaryText': '将在当前对话中打开合同 Excel 导入弹窗，导入完成后会在 AI 对话中反馈结果。',
    }


def _build_contract_page_action(title: str, summary_text: str, workflow: str | None = None) -> dict:
    route_query = {'fromAi': '1'}
    if workflow:
        route_query['workflow'] = workflow
    return {
        'id': f'contract_workflow_{title}',
        'type': 'workflow_contract_page_entry',
        'actionKind': 'workflow',
        'title': title,
        'workflowKey': 'contract_page_entry',
        'routeTitle': '合同管理',
        'routePath': '/data/contract',
        'routeQuery': route_query,
        'openPageLabel': '打开合同管理',
        'summaryText': summary_text,
    }


def build_import_result_action(contract_no: str | None = None, contract_id: int | None = None) -> dict:
    route_query = {'fromAi': '1'}
    if contract_no:
        route_query['contractNo'] = contract_no
    return {
        'id': f'contract_import_result_{contract_no or contract_id or "latest"}',
        'type': 'workflow_contract_import_result',
        'actionKind': 'page',
        'title': '查看合同管理',
        'workflowKey': 'contract_import_result',
        'routeTitle': '合同管理',
        'routePath': '/data/contract',
        'routeQuery': route_query,
        'openPageLabel': '打开合同管理',
        'summaryText': '导入已完成，可打开合同管理查看最新导入结果。',
    }


def _detect_attachment_kind(attachment_paths: list[str] | None) -> str | None:
    if not attachment_paths:
        return None

    normalized_paths = [str(item or '').lower() for item in attachment_paths if item]
    suffixes = {f'.{item.rsplit(".", 1)[-1]}' for item in normalized_paths if '.' in item}

    if '.pdf' in suffixes:
        return 'pdf'
    if suffixes.intersection({'.xlsx', '.xls', '.csv'}):
        return 'excel'

    if any(any(token in path for token in ('合同', 'contract')) for path in normalized_paths):
        return 'contract_document'

    return 'other_attachment'
