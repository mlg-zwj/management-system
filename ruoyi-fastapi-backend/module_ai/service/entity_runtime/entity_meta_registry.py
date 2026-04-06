from typing import Any

from exceptions.exception import ServiceException


class EntityMetaRegistry:
    _ENTITY_META_REQUIRED_KEYS = {
        'entity_title',
        'route_title',
        'route_path',
        'primary_key',
        'primary_prop',
        'submit_base_url',
        'identifier_columns',
        'column_aliases',
        'column_labels',
        'value_mappings',
        'query_ui',
        'create_ui',
    }
    _QUERY_UI_REQUIRED_KEYS = {
        'title',
        'open_page_label',
        'open_dialog_label',
        'list_api_url',
        'route_query_mapping',
        'table_columns',
    }
    _CREATE_UI_REQUIRED_KEYS = {
        'title',
        'open_page_label',
        'direct_submit_label',
        'edit_dialog_label',
        'submit_url',
        'submit_method',
        'required_fields',
        'summary_fields',
        'form_schema',
    }
    _ENTITY_META_VALIDATED = False
    _ENTITY_META = {
        'contract': {
            'entity_title': '合同',
            'route_title': '合同管理',
            'route_path': '/data/contract',
            'primary_key': 'id',
            'primary_prop': 'id',
            'submit_base_url': '/system/contract',
            'identifier_columns': ['contract_no', 'contract_name'],
            'column_aliases': {
                'contract_code': 'contract_no',
                'contractCode': 'contract_no',
                'contract_id': 'id',
                'contractId': 'id',
            },
            'column_labels': {
                'contract_no': '合同编号',
                'contract_name': '合同名称',
                'supplier_id': '供应商ID',
                'supplier_name': '供应商名称',
                'contract_type': '合同类型',
                'contract_amount': '合同金额',
                'sign_date': '签订日期',
                'status': '状态',
                'file_url': '合同文件',
                'remark': '备注',
            },
            'value_mappings': {
                'contract_type': {
                    '1': '采购合同',
                    '2': '销售合同',
                    '3': '加工合同',
                    '4': '其他合同',
                },
                'status': {
                    '1': '待生效',
                    '2': '执行中',
                    '3': '已完成',
                    '4': '已取消',
                    '5': '已终止',
                },
            },
            'query_ui': {
                'entity_title': '合同',
                'title': '合同管理查询结果',
                'route_title': '合同管理',
                'route_path': '/data/contract',
                'open_page_label': '打开合同管理',
                'open_dialog_label': '弹窗查看结果',
                'list_api_url': '/system/contract/list',
                'route_query_mapping': {
                    'contract_no': 'contractNo',
                    'contract_name': 'contractName',
                    'supplier_name': 'supplierName',
                    'status': 'status',
                },
                'table_columns': [
                    {'prop': 'contractNo', 'label': '合同编号', 'tableMinWidth': 180},
                    {'prop': 'contractName', 'label': '合同名称', 'tableMinWidth': 220, 'showOverflowTooltip': True},
                    {'prop': 'supplierName', 'label': '供应商名称', 'tableMinWidth': 180, 'showOverflowTooltip': True},
                    {
                        'prop': 'contractType',
                        'label': '合同类型',
                        'tableMinWidth': 120,
                        'displayAsTag': True,
                        'options': [
                            {'label': '采购合同', 'value': 1, 'tagType': 'primary'},
                            {'label': '销售合同', 'value': 2, 'tagType': 'success'},
                            {'label': '加工合同', 'value': 3, 'tagType': 'warning'},
                            {'label': '其他合同', 'value': 4, 'tagType': 'info'},
                        ],
                    },
                    {'prop': 'contractAmount', 'label': '合同金额', 'tableMinWidth': 140},
                    {'prop': 'signDate', 'label': '签订日期', 'tableMinWidth': 120, 'component': 'date'},
                    {
                        'prop': 'status',
                        'label': '状态',
                        'tableMinWidth': 110,
                        'displayAsTag': True,
                        'options': [
                            {'label': '待生效', 'value': 1, 'tagType': 'info'},
                            {'label': '执行中', 'value': 2, 'tagType': 'warning'},
                            {'label': '已完成', 'value': 3, 'tagType': 'success'},
                            {'label': '已取消', 'value': 4, 'tagType': ''},
                            {'label': '已终止', 'value': 5, 'tagType': 'danger'},
                        ],
                    },
                ],
            },
            'create_ui': {
                'entity_title': '合同',
                'title': '合同新增草稿',
                'route_title': '合同管理',
                'route_path': '/data/contract',
                'open_page_label': '打开合同管理',
                'direct_submit_label': '直接新增',
                'edit_dialog_label': '弹窗编辑新增',
                'submit_url': '/system/contract',
                'submit_method': 'post',
                'required_fields': ['contractNo', 'contractName', 'supplierId', 'supplierName', 'contractType', 'signDate', 'status'],
                'summary_fields': ['contractNo', 'contractName'],
                'form_schema': [
                    {'prop': 'contractNo', 'label': '合同编号', 'component': 'input', 'required': True, 'formSpan': 12},
                    {'prop': 'contractName', 'label': '合同名称', 'component': 'input', 'required': True, 'formSpan': 12},
                    {'prop': 'supplierId', 'label': '供应商ID', 'component': 'number', 'required': True, 'formSpan': 12, 'precision': 0, 'min': 1},
                    {'prop': 'supplierName', 'label': '供应商名称', 'component': 'input', 'required': True, 'formSpan': 12},
                    {
                        'prop': 'contractType',
                        'label': '合同类型',
                        'component': 'select',
                        'required': True,
                        'formSpan': 12,
                        'options': [
                            {'label': '采购合同', 'value': 1},
                            {'label': '销售合同', 'value': 2},
                            {'label': '加工合同', 'value': 3},
                            {'label': '其他合同', 'value': 4},
                        ],
                    },
                    {'prop': 'contractAmount', 'label': '合同金额', 'component': 'number', 'formSpan': 12, 'precision': 2, 'min': 0, 'step': 0.01},
                    {'prop': 'signDate', 'label': '签订日期', 'component': 'date', 'required': True, 'formSpan': 12},
                    {
                        'prop': 'status',
                        'label': '状态',
                        'component': 'select',
                        'required': True,
                        'formSpan': 12,
                        'options': [
                            {'label': '待生效', 'value': 1},
                            {'label': '执行中', 'value': 2},
                            {'label': '已完成', 'value': 3},
                            {'label': '已取消', 'value': 4},
                            {'label': '已终止', 'value': 5},
                        ],
                    },
                    {'prop': 'fileUrl', 'label': '合同文件', 'component': 'input', 'formSpan': 24},
                    {'prop': 'remark', 'label': '备注', 'component': 'textarea', 'formSpan': 24},
                ],
            },
        }
    }

    @classmethod
    def _ensure_validated(cls) -> None:
        if cls._ENTITY_META_VALIDATED:
            return
        cls._validate_registry()
        cls._ENTITY_META_VALIDATED = True

    @classmethod
    def _validate_registry(cls) -> None:
        for table_name, meta in cls._ENTITY_META.items():
            missing_keys = sorted(cls._ENTITY_META_REQUIRED_KEYS - set(meta.keys()))
            if missing_keys:
                raise ServiceException(message=f'实体[{table_name}]元数据缺少字段: {", ".join(missing_keys)}')

            query_ui = meta.get('query_ui') or {}
            missing_query_keys = sorted(cls._QUERY_UI_REQUIRED_KEYS - set(query_ui.keys()))
            if missing_query_keys:
                raise ServiceException(message=f'实体[{table_name}]查询UI缺少字段: {", ".join(missing_query_keys)}')

            create_ui = meta.get('create_ui') or {}
            missing_create_keys = sorted(cls._CREATE_UI_REQUIRED_KEYS - set(create_ui.keys()))
            if missing_create_keys:
                raise ServiceException(message=f'实体[{table_name}]新增UI缺少字段: {", ".join(missing_create_keys)}')

            if not meta.get('primary_key') or not meta.get('primary_prop'):
                raise ServiceException(message=f'实体[{table_name}]缺少主键配置')

            if not isinstance(meta.get('identifier_columns'), list):
                raise ServiceException(message=f'实体[{table_name}]identifier_columns 必须是列表')
            if not isinstance(meta.get('column_aliases'), dict):
                raise ServiceException(message=f'实体[{table_name}]column_aliases 必须是对象')

            form_schema = create_ui.get('form_schema') or []
            if not isinstance(form_schema, list) or not form_schema:
                raise ServiceException(message=f'实体[{table_name}]form_schema 至少要定义一个字段')
            for index, field in enumerate(form_schema, start=1):
                if not field.get('prop') or not field.get('label'):
                    raise ServiceException(message=f'实体[{table_name}]表单字段第{index}项缺少 prop 或 label')

            table_columns = query_ui.get('table_columns') or []
            if not isinstance(table_columns, list) or not table_columns:
                raise ServiceException(message=f'实体[{table_name}]table_columns 至少要定义一列')
            for index, column in enumerate(table_columns, start=1):
                if not column.get('prop') or not column.get('label'):
                    raise ServiceException(message=f'实体[{table_name}]表格列第{index}项缺少 prop 或 label')

    @classmethod
    def list_entity_tables(cls) -> list[str]:
        cls._ensure_validated()
        return list(cls._ENTITY_META.keys())

    @classmethod
    def get_entity_meta(cls, table_name: str) -> dict[str, Any]:
        cls._ensure_validated()
        entity_meta = cls._ENTITY_META.get(table_name)
        if not entity_meta:
            raise ServiceException(message=f'实体[{table_name}]尚未注册到 AI 元数据中心')
        return entity_meta

    @classmethod
    def find_entity_meta(cls, table_name: str) -> dict[str, Any] | None:
        cls._ensure_validated()
        return cls._ENTITY_META.get(table_name)
