import json
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_ai.entity.vo.ai_skill_vo import AiSkillModel
from utils.common_util import CamelCaseUtil, SnakeCaseUtil


class AiSkillRuntimeService:
    """
    Runtime tools for AI skills.
    """

    _IDENTIFIER_PATTERN = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
    _ORDER_BY_PATTERN = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(\s+(asc|desc))?$', re.IGNORECASE)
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
    _MARKDOWN_TABLE_DOC_CACHE: dict[str, dict[str, Any]] | None = None
    _AUTO_FORM_EXCLUDED_COLUMNS = {
        'id',
        'is_deleted',
        'created_at',
        'updated_at',
        'created_by',
        'updated_by',
        'created_by_name',
    }
    # Authoritative entity registry for AI-driven CRUD actions.
    _ENTITY_META = {
        'project': {
            'entity_title': '项目',
            'route_title': '项目管理',
            'route_path': '/data/project',
            'primary_key': 'id',
            'primary_prop': 'id',
            'submit_base_url': '/system/project',
            'identifier_columns': ['project_no', 'project_name'],
            'column_aliases': {
                'project_code': 'project_no',
                'projectCode': 'project_no',
                'project_id': 'id',
                'projectId': 'id',
            },
            'column_labels': {
                'project_no': '项目编号',
                'contract_no': '合同号',
                'project_name': '项目名称',
                'project_type': '项目类型',
                'is_outsourcing': '是否外协',
                'status': '状态',
                'start_date': '开始日期',
                'end_date': '计划完成日期',
                'production_end_date': '生产完成日期',
                'actual_end_date': '实际完成日期',
                'remark': '备注',
            },
            'value_mappings': {
                'project_type': {
                    '1': '新模开发',
                    '2': '备模制作',
                    '3': '项目变更',
                },
                'is_outsourcing': {
                    '0': '否',
                    '1': '是',
                },
                'status': {
                    '1': '未开始',
                    '2': '进行中',
                    '3': '已暂停',
                    '4': '已取消',
                    '5': '已完成',
                },
            },
            'query_ui': {
                'entity_title': '项目',
                'title': '项目管理查询结果',
                'route_title': '项目管理',
                'route_path': '/data/project',
                'open_page_label': '打开项目管理',
                'open_dialog_label': '弹窗查看结果',
                'list_api_url': '/system/project/list',
                'route_query_mapping': {
                    'project_no': 'projectNo',
                    'project_name': 'projectName',
                    'contract_no': 'contractNo',
                    'project_type': 'projectType',
                    'status': 'status',
                },
                'table_columns': [
                    {'prop': 'projectNo', 'label': '项目编号', 'tableMinWidth': 220},
                    {'prop': 'projectName', 'label': '项目名称', 'tableMinWidth': 200, 'showOverflowTooltip': True},
                    {'prop': 'contractNo', 'label': '合同号', 'tableMinWidth': 160},
                    {
                        'prop': 'projectType',
                        'label': '项目类型',
                        'tableMinWidth': 120,
                        'displayAsTag': True,
                        'options': [
                            {'label': '新模开发', 'value': 1, 'tagType': 'primary'},
                            {'label': '备模制作', 'value': 2, 'tagType': 'warning'},
                            {'label': '项目变更', 'value': 3, 'tagType': 'info'},
                        ],
                    },
                    {
                        'prop': 'isOutsourcing',
                        'label': '是否外协',
                        'tableMinWidth': 110,
                        'displayAsTag': True,
                        'options': [
                            {'label': '否', 'value': 0, 'tagType': 'success'},
                            {'label': '是', 'value': 1, 'tagType': 'danger'},
                        ],
                    },
                    {
                        'prop': 'status',
                        'label': '状态',
                        'tableMinWidth': 110,
                        'displayAsTag': True,
                        'options': [
                            {'label': '未开始', 'value': 1, 'tagType': 'info'},
                            {'label': '进行中', 'value': 2, 'tagType': 'primary'},
                            {'label': '已暂停', 'value': 3, 'tagType': 'warning'},
                            {'label': '已取消', 'value': 4, 'tagType': 'danger'},
                            {'label': '已完成', 'value': 5, 'tagType': 'success'},
                        ],
                    },
                    {'prop': 'startDate', 'label': '开始日期', 'tableMinWidth': 120, 'component': 'date'},
                    {'prop': 'endDate', 'label': '计划完成', 'tableMinWidth': 120, 'component': 'date'},
                ],
            },
            'create_ui': {
                'entity_title': '项目',
                'title': '项目新增草稿',
                'route_title': '项目管理',
                'route_path': '/data/project',
                'open_page_label': '打开项目管理',
                'direct_submit_label': '直接新增',
                'edit_dialog_label': '弹窗编辑新增',
                'submit_url': '/system/project',
                'submit_method': 'post',
                'required_fields': ['projectNo', 'projectName', 'projectType', 'contractNo', 'status'],
                'summary_fields': ['projectNo', 'projectName'],
                'form_schema': [
                    {'prop': 'projectNo', 'label': '项目编号', 'component': 'input', 'required': True, 'formSpan': 12},
                    {'prop': 'projectName', 'label': '项目名称', 'component': 'input', 'required': True, 'formSpan': 12},
                    {
                        'prop': 'projectType',
                        'label': '项目类型',
                        'component': 'select',
                        'required': True,
                        'formSpan': 12,
                        'options': [
                            {'label': '新模开发', 'value': 1},
                            {'label': '备模制作', 'value': 2},
                            {'label': '项目变更', 'value': 3},
                        ],
                    },
                    {'prop': 'contractNo', 'label': '合同号', 'component': 'input', 'required': True, 'formSpan': 12},
                    {
                        'prop': 'isOutsourcing',
                        'label': '是否外协',
                        'component': 'select',
                        'formSpan': 12,
                        'options': [{'label': '否', 'value': 0}, {'label': '是', 'value': 1}],
                    },
                    {
                        'prop': 'status',
                        'label': '状态',
                        'component': 'select',
                        'required': True,
                        'formSpan': 12,
                        'options': [
                            {'label': '未开始', 'value': 1},
                            {'label': '进行中', 'value': 2},
                            {'label': '已暂停', 'value': 3},
                            {'label': '已取消', 'value': 4},
                            {'label': '已完成', 'value': 5},
                        ],
                    },
                    {'prop': 'startDate', 'label': '开始日期', 'component': 'date', 'formSpan': 12},
                    {'prop': 'endDate', 'label': '计划完成', 'component': 'date', 'formSpan': 12},
                    {'prop': 'productionEndDate', 'label': '生产完成', 'component': 'date', 'formSpan': 12},
                    {'prop': 'actualEndDate', 'label': '实际完成', 'component': 'date', 'formSpan': 12},
                    {'prop': 'remark', 'label': '备注', 'component': 'textarea', 'formSpan': 24},
                ],
            },
        },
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
        },
        'mold': {
            'entity_title': '模具',
            'route_title': '模具管理',
            'route_path': '/data/mold',
            'primary_key': 'id',
            'primary_prop': 'id',
            'submit_base_url': '/system/mold',
            'identifier_columns': ['mold_no', 'mold_name', 'project_no'],
            'column_aliases': {
                'mold_code': 'mold_no',
                'moldCode': 'mold_no',
                'mold_id': 'id',
                'moldId': 'id',
            },
            'column_labels': {
                'mold_no': '模具编号',
                'mold_name': '模具名称',
                'project_id': '项目ID',
                'project_no': '项目编号',
                'mold_type': '模具类型',
                'cavity_num': '型腔数',
                'material': '材料',
                'weight': '重量',
                'dimension': '外形尺寸',
                'drawing_no': '图号',
                'drawing_version': '图纸版本',
                'quantity': '数量',
                'status': '状态',
                'planned_start_time': '计划开始',
                'planned_end_time': '计划完成',
                'actual_end_time': '实际完成',
                'production_end_time': '投产完成',
                'priority': '优先级',
                'assembly_status': '组装状态',
                'is_complete': '是否齐套',
                'is_outsourced': '是否外协',
                'outsource_supplier_name': '外协供应商',
                'description': '描述',
            },
            'value_mappings': {
                'status': {
                    '0': '未开始',
                    '1': '进行中',
                    '2': '已完成',
                },
                'assembly_status': {
                    '0': '待组装',
                    '1': '组装中',
                    '2': '组装成功',
                    '3': '组装失败',
                },
                'is_complete': {
                    '0': '否',
                    '1': '是',
                },
                'is_outsourced': {
                    '0': '内部',
                    '1': '外协',
                },
            },
            'query_ui': {
                'entity_title': '模具',
                'title': '模具管理查询结果',
                'route_title': '模具管理',
                'route_path': '/data/mold',
                'open_page_label': '打开模具管理',
                'open_dialog_label': '弹窗查看结果',
                'list_api_url': '/system/mold/list',
                'route_query_mapping': {
                    'project_no': 'projectNo',
                    'mold_no': 'moldNo',
                    'mold_name': 'moldName',
                    'status': 'status',
                },
                'table_columns': [
                    {'prop': 'projectNo', 'label': '项目编号', 'tableMinWidth': 150},
                    {'prop': 'moldNo', 'label': '模具编号', 'tableMinWidth': 150},
                    {'prop': 'moldName', 'label': '模具名称', 'tableMinWidth': 220, 'showOverflowTooltip': True},
                    {'prop': 'moldType', 'label': '模具类型', 'tableMinWidth': 120},
                    {'prop': 'cavityNum', 'label': '型腔数', 'tableWidth': 90},
                    {'prop': 'material', 'label': '材料', 'tableWidth': 110},
                    {'prop': 'quantity', 'label': '数量', 'tableWidth': 80},
                    {
                        'prop': 'status',
                        'label': '状态',
                        'tableWidth': 100,
                        'displayAsTag': True,
                        'options': [
                            {'label': '未开始', 'value': 0, 'tagType': 'info'},
                            {'label': '进行中', 'value': 1, 'tagType': 'primary'},
                            {'label': '已完成', 'value': 2, 'tagType': 'success'},
                        ],
                    },
                    {'prop': 'priority', 'label': '优先级', 'tableWidth': 90},
                    {'prop': 'plannedStartTime', 'label': '计划开始', 'tableMinWidth': 120, 'component': 'date'},
                    {'prop': 'plannedEndTime', 'label': '计划完成', 'tableMinWidth': 120, 'component': 'date'},
                ],
            },
            'create_ui': {
                'entity_title': '模具',
                'title': '模具新增草稿',
                'route_title': '模具管理',
                'route_path': '/data/mold',
                'open_page_label': '打开模具管理',
                'direct_submit_label': '直接新增',
                'edit_dialog_label': '弹窗编辑新增',
                'submit_url': '/system/mold',
                'submit_method': 'post',
                'required_fields': ['projectId', 'moldNo', 'moldName', 'status'],
                'summary_fields': ['moldNo', 'moldName'],
                'form_schema': [
                    {'prop': 'projectId', 'label': '项目ID', 'component': 'number', 'required': True, 'formSpan': 12, 'precision': 0, 'min': 1},
                    {'prop': 'projectNo', 'label': '项目编号', 'component': 'input', 'formSpan': 12},
                    {'prop': 'moldNo', 'label': '模具编号', 'component': 'input', 'required': True, 'formSpan': 12},
                    {'prop': 'moldName', 'label': '模具名称', 'component': 'input', 'required': True, 'formSpan': 12},
                    {'prop': 'moldType', 'label': '模具类型', 'component': 'input', 'formSpan': 12},
                    {'prop': 'cavityNum', 'label': '型腔数', 'component': 'number', 'formSpan': 12, 'precision': 0, 'min': 0},
                    {'prop': 'material', 'label': '材料', 'component': 'input', 'formSpan': 12},
                    {'prop': 'weight', 'label': '重量(KG)', 'component': 'number', 'formSpan': 12, 'precision': 2, 'min': 0, 'step': 0.01},
                    {'prop': 'dimension', 'label': '外形尺寸', 'component': 'input', 'formSpan': 12},
                    {'prop': 'quantity', 'label': '数量', 'component': 'number', 'formSpan': 12, 'precision': 0, 'min': 1},
                    {'prop': 'drawingNo', 'label': '图号', 'component': 'input', 'formSpan': 12},
                    {'prop': 'drawingVersion', 'label': '图纸版本', 'component': 'input', 'formSpan': 12},
                    {
                        'prop': 'status',
                        'label': '状态',
                        'component': 'select',
                        'required': True,
                        'formSpan': 12,
                        'options': [
                            {'label': '未开始', 'value': 0},
                            {'label': '进行中', 'value': 1},
                            {'label': '已完成', 'value': 2},
                        ],
                    },
                    {'prop': 'priority', 'label': '优先级', 'component': 'number', 'formSpan': 12, 'precision': 0, 'min': 0},
                    {
                        'prop': 'isOutsourced',
                        'label': '是否外协',
                        'component': 'select',
                        'formSpan': 12,
                        'options': [{'label': '内部', 'value': 0}, {'label': '外协', 'value': 1}],
                    },
                    {
                        'prop': 'assemblyStatus',
                        'label': '组装状态',
                        'component': 'select',
                        'formSpan': 12,
                        'options': [
                            {'label': '待组装', 'value': 0},
                            {'label': '组装中', 'value': 1},
                            {'label': '组装成功', 'value': 2},
                            {'label': '组装失败', 'value': 3},
                        ],
                    },
                    {'prop': 'plannedStartTime', 'label': '计划开始', 'component': 'date', 'formSpan': 12},
                    {'prop': 'plannedEndTime', 'label': '计划完成', 'component': 'date', 'formSpan': 12},
                    {'prop': 'actualEndTime', 'label': '实际完成', 'component': 'date', 'formSpan': 12},
                    {'prop': 'productionEndTime', 'label': '投产完成', 'component': 'date', 'formSpan': 12},
                    {'prop': 'description', 'label': '描述', 'component': 'textarea', 'formSpan': 24},
                ],
            },
        },
        'part': {
            'entity_title': '零件',
            'route_title': '零件管理',
            'route_path': '/data/part',
            'primary_key': 'id',
            'primary_prop': 'id',
            'submit_base_url': '/system/part',
            'identifier_columns': ['part_no', 'part_name', 'mold_no'],
            'column_aliases': {
                'part_code': 'part_no',
                'partCode': 'part_no',
                'part_id': 'id',
                'partId': 'id',
            },
            'column_labels': {
                'part_no': '零件编号',
                'part_name': '零件名称',
                'mold_id': '模具ID',
                'mold_no': '模具编号',
                'process_id': '工艺路线ID',
                'process_name': '工艺路线名称',
                'category': '类别',
                'material': '材质',
                'weight': '重量(KG)',
                'dimension': '尺寸规格',
                'drawing_no': '图号',
                'drawing_version': '图纸版本',
                'hardness': '硬度要求',
                'surface_treatment': '表面处理',
                'long': '长',
                'short': '宽',
                'high': '高',
                'quantity': '数量',
            },
            'value_mappings': {},
            'query_ui': {
                'entity_title': '零件',
                'title': '零件管理查询结果',
                'route_title': '零件管理',
                'route_path': '/data/part',
                'open_page_label': '打开零件管理',
                'open_dialog_label': '弹窗查看结果',
                'list_api_url': '/system/part/list',
                'route_query_mapping': {
                    'mold_no': 'moldNo',
                    'part_no': 'partNo',
                    'part_name': 'partName',
                    'category': 'category',
                },
                'table_columns': [
                    {'prop': 'moldNo', 'label': '模具编号', 'tableMinWidth': 150},
                    {'prop': 'partNo', 'label': '零件编号', 'tableMinWidth': 150},
                    {'prop': 'partName', 'label': '零件名称', 'tableMinWidth': 220, 'showOverflowTooltip': True},
                    {'prop': 'category', 'label': '类别', 'tableWidth': 110},
                    {'prop': 'material', 'label': '材质', 'tableWidth': 110},
                    {'prop': 'drawingNo', 'label': '图号', 'tableWidth': 140},
                    {'prop': 'quantity', 'label': '数量', 'tableWidth': 80},
                    {'prop': 'hardness', 'label': '硬度要求', 'tableMinWidth': 120, 'showOverflowTooltip': True},
                ],
            },
            'create_ui': {
                'entity_title': '零件',
                'title': '零件新增草稿',
                'route_title': '零件管理',
                'route_path': '/data/part',
                'open_page_label': '打开零件管理',
                'direct_submit_label': '直接新增',
                'edit_dialog_label': '弹窗编辑新增',
                'submit_url': '/system/part',
                'submit_method': 'post',
                'required_fields': ['moldId', 'partNo', 'partName'],
                'summary_fields': ['partNo', 'partName'],
                'form_schema': [
                    {'prop': 'moldId', 'label': '关联模具', 'component': 'number', 'required': True, 'formSpan': 12, 'precision': 0, 'min': 1},
                    {'prop': 'moldNo', 'label': '模具编号', 'component': 'input', 'formSpan': 12},
                    {'prop': 'partNo', 'label': '零件编号', 'component': 'input', 'required': True, 'formSpan': 12},
                    {'prop': 'partName', 'label': '零件名称', 'component': 'input', 'required': True, 'formSpan': 12},
                    {'prop': 'category', 'label': '类别', 'component': 'input', 'formSpan': 12},
                    {'prop': 'processId', 'label': '工艺路线ID', 'component': 'input', 'formSpan': 12},
                    {'prop': 'processName', 'label': '工艺路线名称', 'component': 'input', 'formSpan': 12},
                    {'prop': 'material', 'label': '材质', 'component': 'input', 'formSpan': 12},
                    {'prop': 'weight', 'label': '重量(KG)', 'component': 'number', 'formSpan': 12, 'precision': 2, 'min': 0, 'step': 0.01},
                    {'prop': 'dimension', 'label': '尺寸规格', 'component': 'input', 'formSpan': 12},
                    {'prop': 'quantity', 'label': '数量', 'component': 'number', 'formSpan': 12, 'precision': 0, 'min': 1},
                    {'prop': 'drawingNo', 'label': '图号', 'component': 'input', 'formSpan': 12},
                    {'prop': 'drawingVersion', 'label': '图纸版本', 'component': 'input', 'formSpan': 12},
                    {'prop': 'hardness', 'label': '硬度要求', 'component': 'input', 'formSpan': 12},
                    {'prop': 'surfaceTreatment', 'label': '表面处理', 'component': 'input', 'formSpan': 12},
                    {'prop': 'long', 'label': '长', 'component': 'number', 'formSpan': 8, 'precision': 0, 'min': 0},
                    {'prop': 'short', 'label': '宽', 'component': 'number', 'formSpan': 8, 'precision': 0, 'min': 0},
                    {'prop': 'high', 'label': '高', 'component': 'number', 'formSpan': 8, 'precision': 0, 'min': 0},
                ],
            },
        },
    }

    @classmethod
    def build_skill_prompt(cls, skill: AiSkillModel) -> str:
        allowed_tables = ', '.join(cls.parse_allowed_tables(skill.allowed_tables))
        base_lines = [
            f'当前启用技能: {skill.skill_name}({skill.skill_code})。',
            skill.description or '该技能可用于数据库表的查询与维护。',
            f'允许访问的表: {allowed_tables or "未配置"}。',
            '如果用户要求查库或修改数据，优先使用工具，不要凭空编造结果。',
            '执行 update/delete 前必须核对筛选条件，避免影响过多记录。',
            '对于新增类需求，先整理出拟新增的数据草稿，再等待用户确认，不要在未确认时直接写库。',
            '当用户要求新增、创建、录入、生成新增草稿时，如果目标表明确，优先调用 insert_table_row 且 confirm=false 来生成草稿预览和前端操作按钮。',
            '即使字段信息暂时不完整，也应尽量整理已知字段并调用 insert_table_row；不要只返回一段让用户手工填写字段名的说明。',
            '当用户要求修改、更新、编辑数据时，如果目标表明确，优先调用 update_table_rows 且 confirm=false 来生成修改预览和前端操作按钮。',
            '当用户要求删除数据时，如果目标表明确，优先调用 delete_table_rows 且 confirm=false 来生成删除预览和前端操作按钮。',
            '注意区分主键ID和业务编号：本系统 project/contract/mold/part 的主键字段通常是整数 id，像项目编号、合同编号、模具编号、零件编号应优先使用 *_no 字段过滤。',
            '查询类工具返回结果后，先理解结果，再用自然语言给出结论。',
            '默认使用简洁文本或项目列表回答，不要输出 Markdown 表格，也不要把工具返回的 JSON 或整行数据原样贴给用户。',
            '除非用户明确要求原始数据、完整字段、JSON 或表格，否则只总结数量、关键字段、状态、时间等重点信息。',
            '当用户明确要求原始数据、JSON 或表格时，可以在查询工具中传入 include_raw=true。',
        ]
        if skill.confirm_required == 'Y':
            base_lines.append('insert/update/delete 工具默认需要确认；未确认时先返回预览。')
        if skill.trigger_hint:
            base_lines.append(f'触发提示: {skill.trigger_hint}')
        return '\n'.join(base_lines)

    @classmethod
    def parse_allowed_tables(cls, allowed_tables: str | None) -> list[str]:
        if not allowed_tables:
            return []

        raw = allowed_tables.strip()
        if not raw:
            return []

        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [item.strip() for item in parsed if isinstance(item, str) and item.strip()]
        except json.JSONDecodeError:
            pass

        return [item.strip() for item in re.split(r'[\n,，]+', raw) if item and item.strip()]

    @classmethod
    def _ensure_entity_meta_validated(cls) -> None:
        if cls._ENTITY_META_VALIDATED:
            return
        cls._validate_entity_meta_registry()
        cls._ENTITY_META_VALIDATED = True

    @classmethod
    def _validate_entity_meta_registry(cls) -> None:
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
                prop = field.get('prop')
                label = field.get('label')
                if not prop or not label:
                    raise ServiceException(message=f'实体[{table_name}]表单字段第{index}项缺少 prop 或 label')

            table_columns = query_ui.get('table_columns') or []
            if not isinstance(table_columns, list) or not table_columns:
                raise ServiceException(message=f'实体[{table_name}]table_columns 至少要定义一列')
            for index, column in enumerate(table_columns, start=1):
                prop = column.get('prop')
                label = column.get('label')
                if not prop or not label:
                    raise ServiceException(message=f'实体[{table_name}]表格列第{index}项缺少 prop 或 label')

    @classmethod
    def _get_entity_meta(cls, table_name: str) -> dict[str, Any]:
        cls._ensure_entity_meta_validated()
        entity_meta = cls._ENTITY_META.get(table_name)
        if not entity_meta:
            raise ServiceException(message=f'实体[{table_name}]尚未注册到 AI 元数据中心')
        return entity_meta

    @classmethod
    def _find_entity_meta(cls, table_name: str) -> dict[str, Any] | None:
        cls._ensure_entity_meta_validated()
        return cls._ENTITY_META.get(table_name)

    @classmethod
    def get_entity_meta_checklist(cls) -> dict[str, Any]:
        """
        Standard checklist for onboarding a new entity into the generic AI CRUD engine.
        """
        return {
            'entity_meta_required_keys': sorted(cls._ENTITY_META_REQUIRED_KEYS),
            'query_ui_required_keys': sorted(cls._QUERY_UI_REQUIRED_KEYS),
            'create_ui_required_keys': sorted(cls._CREATE_UI_REQUIRED_KEYS),
            'notes': [
                'primary_key 和 primary_prop 必须对应真实主键字段',
                'identifier_columns 用于把业务编号和名称类输入纠偏到正确字段',
                'column_aliases 用于兼容 AI 常见字段别名',
                'query_ui.table_columns 用于统一结果弹窗和列表预览',
                'create_ui.form_schema 用于统一新增/修改弹窗',
            ],
        }

    @classmethod
    def _get_markdown_table_doc_path(cls) -> Path | None:
        candidate_paths = [
            Path(__file__).resolve().parents[3] / '数据库表.md',
            Path.cwd() / '数据库表.md',
        ]
        for path in candidate_paths:
            if path.exists() and path.is_file():
                return path
        return None

    @classmethod
    def _get_markdown_table_docs(cls) -> dict[str, dict[str, Any]]:
        if cls._MARKDOWN_TABLE_DOC_CACHE is not None:
            return cls._MARKDOWN_TABLE_DOC_CACHE

        doc_path = cls._get_markdown_table_doc_path()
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
    def _get_markdown_table_doc(cls, table_name: str) -> dict[str, Any]:
        return cls._get_markdown_table_docs().get(table_name, {})

    @classmethod
    def _get_markdown_table_columns(cls, table_name: str) -> list[dict[str, Any]]:
        return cls._get_markdown_table_doc(table_name).get('columns', [])

    @classmethod
    def _get_markdown_column_comments(cls, table_name: str) -> dict[str, str]:
        return cls._get_markdown_table_doc(table_name).get('column_comments', {})

    @classmethod
    def _get_markdown_column_types(cls, table_name: str) -> dict[str, str]:
        return cls._get_markdown_table_doc(table_name).get('column_types', {})

    @classmethod
    def build_tools(cls, query_db: AsyncSession, skill: AiSkillModel) -> list[Any]:
        if skill.skill_code != 'db_assistant':
            return []

        cls._ensure_entity_meta_validated()

        allowed_tables = cls.parse_allowed_tables(skill.allowed_tables)
        if not allowed_tables:
            raise ServiceException(message='数据库技能未配置可访问数据表')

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
            return cls._build_table_schema_summary_with_docs(normalized_table, rows)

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
            summary = cls._build_query_result_summary(normalized_table, rows, filters, order_by, limit)
            if not include_raw:
                return summary
            return f"{summary}\n\n原始数据(JSON):\n{cls._json_dumps({'table': normalized_table, 'rows': rows, 'count': len(rows)})}"

        @tool
        async def insert_table_row(
            table_name: str,
            data: dict[str, Any],
            confirm: bool = False,
        ) -> str:
            """向指定表插入一条记录。data 为列名和值；confirm=false 时可用于生成新增草稿预览，字段可部分缺失；confirm=true 时才会真正执行写入。"""
            normalized_table = cls._validate_table_name(table_name, allowed_tables)
            payload = cls._validate_payload_dict(data, 'data', normalized_table)
            if not payload and confirm:
                raise ServiceException(message='插入数据不能为空')
            if skill.confirm_required == 'Y' and not confirm:
                cls._record_create_ui_action(query_db, normalized_table, payload)
                return cls._json_dumps({'preview': True, 'action': 'insert', 'table': normalized_table, 'data': payload})

            sql, params = cls._build_insert_sql(normalized_table, payload)
            await query_db.execute(text(sql), params)
            return cls._json_dumps({'success': True, 'action': 'insert', 'table': normalized_table, 'data': payload})

        @tool
        async def update_table_rows(
            table_name: str,
            filters: dict[str, Any],
            data: dict[str, Any],
            confirm: bool = False,
        ) -> str:
            """更新指定表数据。filters 为等值筛选条件，data 为待更新字段。"""
            normalized_table = cls._validate_table_name(table_name, allowed_tables)
            where_filters = cls._validate_payload_dict(filters, 'filters', normalized_table)
            payload = cls._validate_payload_dict(data, 'data', normalized_table)
            if not where_filters:
                raise ServiceException(message='更新操作必须提供筛选条件')
            if not payload:
                raise ServiceException(message='更新数据不能为空')

            matched_count = await cls._count_rows(query_db, normalized_table, where_filters)
            if skill.confirm_required == 'Y' and not confirm:
                preview_rows = await cls._preview_rows(query_db, normalized_table, where_filters)
                cls._record_update_ui_action(query_db, normalized_table, where_filters, payload, matched_count, preview_rows)
                return cls._json_dumps(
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
            return cls._json_dumps(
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
            where_filters = cls._validate_payload_dict(filters, 'filters', normalized_table)
            if not where_filters:
                raise ServiceException(message='删除操作必须提供筛选条件')

            matched_count = await cls._count_rows(query_db, normalized_table, where_filters)
            if skill.confirm_required == 'Y' and not confirm:
                preview_rows = await cls._preview_rows(query_db, normalized_table, where_filters)
                cls._record_delete_ui_action(query_db, normalized_table, where_filters, matched_count, preview_rows)
                return cls._json_dumps(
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
            return cls._json_dumps(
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
    async def _count_rows(cls, query_db: AsyncSession, table_name: str, filters: dict[str, Any]) -> int:
        where_sql, params = cls._build_where_clause(filters, table_name=table_name)
        sql = f'SELECT COUNT(*) AS total FROM {table_name}{where_sql}'
        result = await query_db.execute(text(sql), params)
        return int(result.scalar() or 0)

    @classmethod
    async def _preview_rows(
        cls, query_db: AsyncSession, table_name: str, filters: dict[str, Any], limit: int = 5
    ) -> list[dict[str, Any]]:
        sql, params = cls._build_select_sql(table_name, filters, limit, None)
        result = await query_db.execute(text(sql), params)
        return [dict(item) for item in result.mappings().all()]

    @classmethod
    def _validate_table_name(cls, table_name: str, allowed_tables: list[str]) -> str:
        normalized = (table_name or '').strip()
        if not normalized:
            raise ServiceException(message='缺少数据表名称')
        if not cls._IDENTIFIER_PATTERN.match(normalized):
            raise ServiceException(message='非法的数据表名称')
        if normalized not in allowed_tables:
            raise ServiceException(message=f'数据表[{normalized}]不在当前技能允许范围内')
        return normalized

    @classmethod
    def _validate_column_name(cls, column_name: str) -> str:
        normalized = (column_name or '').strip()
        if not normalized or not cls._IDENTIFIER_PATTERN.match(normalized):
            raise ServiceException(message=f'非法的列名: {column_name}')
        return normalized

    @classmethod
    def _normalize_table_column_name(cls, table_name: str, column_name: str) -> str:
        normalized = cls._validate_column_name(column_name)
        entity_meta = cls._find_entity_meta(table_name) or {}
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
        entity_meta = cls._find_entity_meta(table_name) or {}
        known_columns = set(entity_meta.get('column_labels', {}).keys())
        known_columns.update(item.get('column_name') for item in cls._get_markdown_table_columns(table_name))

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
        entity_meta = cls._find_entity_meta(table_name) or {}
        if not entity_meta:
            return column_name
        primary_key = entity_meta.get('primary_key')
        if column_name != primary_key:
            return column_name

        # If the model guessed "id" but the user actually provided a business number
        # like BCD-506-B04041578, redirect the filter to the configured identifier column.
        if isinstance(value, str) and value.strip() and not value.strip().isdigit():
            identifier_columns = entity_meta.get('identifier_columns', [])
            if identifier_columns:
                return identifier_columns[0]
        return column_name

    @classmethod
    def _validate_payload_dict(
        cls, payload: dict[str, Any] | None, field_name: str, table_name: str | None = None
    ) -> dict[str, Any]:
        if payload is None:
            return {}
        if not isinstance(payload, dict):
            raise ServiceException(message=f'{field_name} 必须是对象')

        validated: dict[str, Any] = {}
        for key, value in payload.items():
            normalized_key = (
                cls._normalize_table_column_name(table_name, str(key))
                if table_name
                else cls._validate_column_name(str(key))
            )
            if table_name and field_name == 'filters':
                normalized_key = cls._normalize_filter_column_by_value(table_name, normalized_key, value)
            if table_name:
                known_columns = cls._get_known_columns(table_name)
                if known_columns and normalized_key not in known_columns:
                    raise ServiceException(message=f'表[{table_name}]不存在字段[{key}]，请使用真实字段名')
            validated[normalized_key] = value
        return validated

    @classmethod
    def _build_where_clause(
        cls, filters: dict[str, Any] | None, param_prefix: str = 'w', table_name: str | None = None
    ) -> tuple[str, dict[str, Any]]:
        validated_filters = cls._validate_payload_dict(filters, 'filters', table_name)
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
        entity_meta = cls._find_entity_meta(table_name) or {}
        if not entity_meta.get('query_ui'):
            return

        ui_actions = query_db.info.setdefault('ai_ui_actions', [])
        ui_actions.append(cls.build_query_action(table_name, rows, filters, limit, order_by))

    @classmethod
    def _record_create_ui_action(
        cls, query_db: AsyncSession, table_name: str, payload: dict[str, Any]
    ) -> None:
        entity_meta = cls._find_entity_meta(table_name) or {}
        if not entity_meta.get('create_ui'):
            return

        ui_actions = query_db.info.setdefault('ai_ui_actions', [])
        ui_actions.append(cls.build_create_action(table_name, payload))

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
        entity_meta = cls._find_entity_meta(table_name) or {}
        if not entity_meta.get('create_ui'):
            return

        ui_actions = query_db.info.setdefault('ai_ui_actions', [])
        ui_actions.append(cls.build_update_action(table_name, filters, payload, matched_count, preview_rows))

    @classmethod
    def _record_delete_ui_action(
        cls,
        query_db: AsyncSession,
        table_name: str,
        filters: dict[str, Any],
        matched_count: int,
        preview_rows: list[dict[str, Any]],
    ) -> None:
        entity_meta = cls._find_entity_meta(table_name) or {}
        if not entity_meta.get('query_ui'):
            return

        ui_actions = query_db.info.setdefault('ai_ui_actions', [])
        ui_actions.append(cls.build_delete_action(table_name, filters, matched_count, preview_rows))

    @classmethod
    def build_query_action(
        cls,
        table_name: str,
        rows: list[dict[str, Any]],
        filters: dict[str, Any] | None,
        limit: int,
        order_by: str | None,
    ) -> dict[str, Any]:
        entity_meta = cls._get_entity_meta(table_name)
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
            'filters': cls._to_jsonable(filters or {}),
            'summaryText': (
                f'本次 AI 查询返回 {returned_count} 条{entity_title}记录，'
                f'可在弹窗内快速查看，也可以打开{route_title}页继续操作。'
            ),
            'tableColumns': cls._to_jsonable(config.get('table_columns', [])),
            'previewRows': cls._to_jsonable(preview_rows),
            'fetchConfig': {
                'url': config.get('list_api_url'),
                'method': 'get',
                'params': cls._to_jsonable(route_query),
                'rowsPath': 'rows',
                'totalPath': 'total',
            },
        }

    @classmethod
    def build_create_action(cls, table_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        entity_meta = cls._get_entity_meta(table_name)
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
            'directSubmitLabel': (
                config.get('direct_submit_label')
                if cls._can_direct_submit_create(table_name, draft_data)
                else None
            ),
            'editDialogLabel': config.get('edit_dialog_label') or '弹窗编辑新增',
            'draftData': cls._to_jsonable(draft_data),
            'summaryFields': cls._to_jsonable(config.get('summary_fields', [])),
            'formSchema': cls._to_jsonable(resolved_form_schema),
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
        entity_meta = cls._get_entity_meta(table_name)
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
            'filters': cls._to_jsonable(filters),
            'updateData': cls._to_jsonable(CamelCaseUtil.transform_result(payload)),
            'draftData': cls._to_jsonable(draft_data),
            'matchedCount': matched_count,
            'summaryFields': cls._to_jsonable(create_config.get('summary_fields', [])),
            'formSchema': cls._to_jsonable(resolved_form_schema) if allow_form_submit else [],
            'tableColumns': cls._to_jsonable(query_config.get('table_columns', [])),
            'previewRows': cls._to_jsonable(preview_rows_camel),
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
                'params': cls._to_jsonable(cls._build_route_query(query_config, filters, len(preview_rows) or 10)),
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
        entity_meta = cls._get_entity_meta(table_name)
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
            'filters': cls._to_jsonable(filters),
            'draftData': cls._to_jsonable(single_preview_row),
            'matchedCount': matched_count,
            'summaryFields': cls._to_jsonable(create_config.get('summary_fields', [])),
            'tableColumns': cls._to_jsonable(query_config.get('table_columns', [])),
            'previewRows': cls._to_jsonable(preview_rows_camel),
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
                'params': cls._to_jsonable(cls._build_route_query(query_config, filters, len(preview_rows) or 10)),
                'rowsPath': 'rows',
                'totalPath': 'total',
            },
        }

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
        merged = cls._to_jsonable(base_payload or {})
        merged.update(cls._to_jsonable(override_payload or {}))
        return merged

    @classmethod
    def _build_resolved_form_schema(cls, table_name: str) -> list[dict[str, Any]]:
        entity_meta = cls._get_entity_meta(table_name)
        create_config = entity_meta.get('create_ui', {})
        configured_schema = [dict(item) for item in create_config.get('form_schema', [])]
        existing_props = {item.get('prop') for item in configured_schema if item.get('prop')}
        primary_key = entity_meta.get('primary_key')

        for column in cls._get_markdown_table_columns(table_name):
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
        data_type = cls._get_markdown_column_types(table_name).get(column_name, '')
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
        config = cls._get_entity_meta(table_name).get('create_ui', {})
        required_fields = config.get('required_fields', [])
        return all(payload.get(field) not in (None, '') for field in required_fields)

    @classmethod
    def _can_direct_submit_update(cls, table_name: str, payload: dict[str, Any]) -> bool:
        entity_meta = cls._get_entity_meta(table_name)
        primary_prop = entity_meta.get('primary_prop')
        return bool(primary_prop and payload.get(primary_prop) not in (None, ''))

    @classmethod
    def _can_direct_submit_delete(cls, table_name: str, payload: dict[str, Any]) -> bool:
        entity_meta = cls._get_entity_meta(table_name)
        primary_prop = entity_meta.get('primary_prop')
        return bool(primary_prop and payload.get(primary_prop) not in (None, ''))

    @classmethod
    def _build_table_schema_summary(cls, table_name: str, columns: list[dict[str, Any]]) -> str:
        lines = [f'数据表 {table_name} 共 {len(columns)} 个字段。', '字段定义如下:']
        for index, column in enumerate(columns, start=1):
            column_name = column.get('column_name') or '-'
            data_type = column.get('data_type') or '-'
            nullable = '可空' if str(column.get('is_nullable') or '').upper() == 'YES' else '非空'
            default = column.get('column_default')
            detail = f'{index}. {column_name}: {data_type}，{nullable}'
            if default not in (None, ''):
                detail += f'，默认值={cls._format_value(default)}'
            lines.append(detail)
        return '\n'.join(lines)

    @classmethod
    def _build_table_schema_summary_with_docs(cls, table_name: str, columns: list[dict[str, Any]]) -> str:
        column_comments = cls._get_markdown_column_comments(table_name)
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
    def _build_query_result_summary(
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
        lines.append(f"建议关注字段: {', '.join(cls._display_column_name(table_name, column) for column in summary_columns)}。")
        lines.append('记录摘要:')
        for index, row in enumerate(rows, start=1):
            lines.append(f'{index}. {cls._format_row_summary(table_name, row, summary_columns)}')
        return '\n'.join(lines)

    @classmethod
    def _select_summary_columns(cls, rows: list[dict[str, Any]], max_columns: int = 6) -> list[str]:
        if not rows:
            return []

        candidate_columns = list(rows[0].keys())
        priority_tokens = [
            'id',
            'no',
            'code',
            'name',
            'title',
            'project',
            'contract',
            'customer',
            'type',
            'status',
            'source',
            'start',
            'end',
            'date',
            'time',
            'amount',
            'price',
            'count',
            'remark',
        ]

        scored_columns: list[tuple[int, int, str]] = []
        for index, column in enumerate(candidate_columns):
            lowered = column.lower()
            priority = next((rank for rank, token in enumerate(priority_tokens) if token in lowered), len(priority_tokens))
            has_value = any(row.get(column) not in (None, '', []) for row in rows)
            if has_value:
                scored_columns.append((priority, index, column))

        scored_columns.sort()
        selected = [column for _, _, column in scored_columns[:max_columns]]
        if selected:
            return selected

        return candidate_columns[:max_columns]

    @classmethod
    def _format_row_summary(cls, table_name: str, row: dict[str, Any], columns: list[str]) -> str:
        pairs = []
        for column in columns:
            if column not in row:
                continue
            value = row.get(column)
            if value in (None, '', []):
                continue
            pairs.append(
                f'{cls._display_column_name(table_name, column)}={cls._format_field_value(table_name, column, value)}'
            )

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
            table_mapping = (cls._find_entity_meta(table_name) or {}).get('column_labels', {})
            if column_name in table_mapping:
                return table_mapping[column_name]
            markdown_comments = cls._get_markdown_column_comments(table_name)
            if column_name in markdown_comments:
                return markdown_comments[column_name]
        return column_name

    @classmethod
    def _format_field_value(cls, table_name: str | None, column_name: str, value: Any) -> str:
        mapping = {}
        if table_name:
            mapping = (cls._find_entity_meta(table_name) or {}).get('value_mappings', {}).get(column_name, {})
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
    def _to_jsonable(cls, value: Any) -> Any:
        return json.loads(cls._json_dumps(value))

    @classmethod
    def _format_value(cls, value: Any, max_length: int = 40) -> str:
        if isinstance(value, Decimal):
            text = str(float(value))
        elif isinstance(value, (datetime, date)):
            text = value.isoformat()
        elif isinstance(value, (dict, list)):
            text = cls._json_dumps(value)
        else:
            text = str(value)

        text = text.replace('\r', ' ').replace('\n', ' ').strip()
        if len(text) > max_length:
            return text[: max_length - 3] + '...'
        return text

    @classmethod
    def _json_dumps(cls, payload: Any) -> str:
        return json.dumps(payload, ensure_ascii=False, default=cls._json_default)

    @classmethod
    def _json_default(cls, value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return str(value)
