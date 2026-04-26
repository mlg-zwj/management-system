from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.contract_dao import ContractDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.dao.project_node_dao import ProjectNodeDao
from module_admin.entity.do.contract_do import Contract
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.project_do import Project
from module_admin.service.contract_service import ContractService
from module_ai.entity.vo.ai_skill_vo import AiSkillModel
from module_ai.service.entity_runtime.entity_action_builder import EntityActionBuilder
from module_ai.service.entity_runtime.entity_action_runtime_service import EntityActionRuntimeService
from utils.common_util import SnakeCaseUtil

from .actions import (
    build_contract_detail_action,
    build_contract_management_action,
    build_contract_query_prompt_action,
    build_contract_tab_query_action,
    build_query_result_action,
    change_columns,
    mold_columns,
    part_columns,
    payment_plan_columns,
    payment_record_columns,
    progress_columns,
    project_columns,
    record_ui_action,
)


class ContractDomainToolService:
    RELATION_REGISTRY = [
        'project.contract_no -> contract.contract_no',
        'project.contract_id -> contract.id',
        'contract_change.contract_id -> contract.id',
        'contract_payment_plan.contract_id -> contract.id',
        'payment_record.contract_id -> contract.id',
        'mold.project_id -> project.id',
        'part.mold_id -> mold.id',
        'part -> mold -> project -> contract',
    ]

    @classmethod
    def build_tools(cls, query_db: AsyncSession, skill: AiSkillModel) -> list[Any]:
        try:
            from langchain_core.tools import tool
        except ImportError as exc:
            raise ServiceException(message='缺少 langchain-core 依赖，无法加载合同域工具') from exc

        @tool
        async def list_contract_domain_capabilities() -> str:
            """列出合同域助手已显式掌握的关系和动作。"""
            return '\n'.join(
                [
                    '合同域助手当前已显式注册以下关系:',
                    *[f'{index}. {item}' for index, item in enumerate(cls.RELATION_REGISTRY, start=1)],
                    '',
                    '优先动作: contract_query, contract_detail, contract_related_projects, contract_changes, contract_payment_plans, contract_payment_records, contract_related_molds, contract_related_parts, contract_progress_summary, project_to_contract, mold_to_contract, part_to_contract。',
                ]
            )

        @tool
        async def contract_query(
            filters: dict[str, Any] | None = None,
            limit: int = 10,
            order_by: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查询合同列表。适用于查看合同、筛选合同、查询合同基本信息。"""
            normalized_filters = cls._normalize_contract_filters(filters)
            rows = await cls._query_contract_rows(query_db, normalized_filters, limit, order_by)
            record_ui_action(
                query_db,
                EntityActionRuntimeService.build_query_action('contract', rows, normalized_filters, limit, order_by),
            )
            summary = cls._summarize_contract_rows(rows, normalized_filters)
            return cls._maybe_append_raw(summary, {'filters': normalized_filters, 'rows': rows}, include_raw)

        @tool
        async def contract_detail(
            contract_id: int | str | None = None,
            contract_no: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查看单个合同详情。"""
            contract = await cls._resolve_contract(query_db, contract_id=contract_id, contract_no=contract_no)
            contract_row = cls._contract_row(contract)
            record_ui_action(query_db, build_contract_detail_action(contract_row))
            summary = cls._summarize_contract_detail(contract_row)
            return cls._maybe_append_raw(summary, contract_row, include_raw)

        @tool
        async def contract_related_projects(
            contract_id: int | str | None = None,
            contract_no: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查询合同关联项目。适用于“这个合同关联了哪些项目”。"""
            contract = await cls._resolve_contract(query_db, contract_id=contract_id, contract_no=contract_no)
            contract_row = cls._contract_row(contract)
            projects = await cls._get_projects_by_contract(query_db, contract)
            project_rows = [cls._project_row(item) for item in projects]
            record_ui_action(
                query_db,
                build_contract_tab_query_action(
                    contract_row=contract_row,
                    title='合同关联项目',
                    summary_text=f"已整理合同 {contract.contract_no or contract.id} 的关联项目，可在弹窗查看，也可打开合同详情页进入“关联项目”标签。",
                    preview_rows=project_rows,
                    table_columns=project_columns(),
                    tab='projects',
                    fetch_config={
                        'url': '/system/project/list',
                        'method': 'get',
                        'params': {'pageNum': 1, 'pageSize': 100, 'contractNo': contract.contract_no},
                        'rowsPath': 'rows',
                        'totalPath': 'total',
                    },
                    table_name='project',
                ),
            )
            summary = cls._summarize_related_projects(contract_row, projects)
            return cls._maybe_append_raw(summary, {'contract': contract_row, 'projects': project_rows}, include_raw)

        @tool
        async def contract_changes(
            contract_id: int | str | None = None,
            contract_no: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查询合同变更记录。"""
            contract = await cls._resolve_contract(query_db, contract_id=contract_id, contract_no=contract_no)
            contract_row = cls._contract_row(contract)
            change_rows = [item.model_dump(by_alias=False) for item in await ContractService.get_contract_change_list_services(query_db, int(contract.id))]
            record_ui_action(
                query_db,
                build_contract_tab_query_action(
                    contract_row=contract_row,
                    title='合同变更记录',
                    summary_text=f"已整理合同 {contract.contract_no or contract.id} 的变更记录，可打开合同详情页进入“合同变更记录”标签继续查看。",
                    preview_rows=change_rows,
                    table_columns=change_columns(),
                    tab='changes',
                    fetch_config={'url': f'/system/contract/change/list/{contract.id}', 'method': 'get', 'rowsPath': 'data', 'totalPath': 'total'},
                    table_name='contract_change',
                ),
            )
            summary = cls._summarize_change_rows(contract_row, change_rows)
            return cls._maybe_append_raw(summary, {'contract': contract_row, 'changes': change_rows}, include_raw)

        @tool
        async def contract_payment_plans(
            contract_id: int | str | None = None,
            contract_no: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查询合同付款计划。"""
            contract = await cls._resolve_contract(query_db, contract_id=contract_id, contract_no=contract_no)
            contract_row = cls._contract_row(contract)
            plan_rows = [item.model_dump(by_alias=False) for item in await ContractService.get_payment_plan_list_services(query_db, int(contract.id))]
            record_ui_action(
                query_db,
                build_contract_tab_query_action(
                    contract_row=contract_row,
                    title='合同付款计划',
                    summary_text=f"已整理合同 {contract.contract_no or contract.id} 的付款计划，可打开合同详情页进入“付款明细”标签继续查看。",
                    preview_rows=plan_rows,
                    table_columns=payment_plan_columns(),
                    tab='payment',
                    fetch_config={'url': f'/system/contract/paymentPlan/list/{contract.id}', 'method': 'get', 'rowsPath': 'data', 'totalPath': 'total'},
                    table_name='contract_payment_plan',
                ),
            )
            summary = cls._summarize_payment_plan_rows(contract_row, plan_rows)
            return cls._maybe_append_raw(summary, {'contract': contract_row, 'paymentPlans': plan_rows}, include_raw)

        @tool
        async def contract_payment_records(
            contract_id: int | str | None = None,
            contract_no: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查询合同付款记录。"""
            contract = await cls._resolve_contract(query_db, contract_id=contract_id, contract_no=contract_no)
            contract_row = cls._contract_row(contract)
            payment_rows = [item.model_dump(by_alias=False) for item in await ContractService.get_payment_record_list_services(query_db, int(contract.id))]
            record_ui_action(
                query_db,
                build_contract_tab_query_action(
                    contract_row=contract_row,
                    title='合同付款记录',
                    summary_text=f"已整理合同 {contract.contract_no or contract.id} 的付款记录，可打开合同详情页进入“付款明细”标签继续查看。",
                    preview_rows=payment_rows,
                    table_columns=payment_record_columns(),
                    tab='payment',
                    fetch_config={'url': f'/system/contract/paymentRecord/list/{contract.id}', 'method': 'get', 'rowsPath': 'data', 'totalPath': 'total'},
                    table_name='payment_record',
                ),
            )
            summary = cls._summarize_payment_record_rows(contract_row, payment_rows)
            return cls._maybe_append_raw(summary, {'contract': contract_row, 'paymentRecords': payment_rows}, include_raw)

        @tool
        async def contract_related_molds(
            contract_id: int | str | None = None,
            contract_no: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查询合同相关模具。"""
            contract = await cls._resolve_contract(query_db, contract_id=contract_id, contract_no=contract_no)
            contract_row = cls._contract_row(contract)
            molds = await cls._get_molds_by_projects(query_db, await cls._get_projects_by_contract(query_db, contract))
            mold_rows = [cls._mold_row(item) for item in molds]
            record_ui_action(
                query_db,
                build_query_result_action(
                    title='合同相关模具',
                    summary_text=f"已整理合同 {contract.contract_no or contract.id} 关联的模具，可先在弹窗查看，再打开合同详情页回到项目链路继续追踪。",
                    preview_rows=mold_rows,
                    table_columns=mold_columns(),
                    route_path=f'/system/contract-detail/index/{contract.id}',
                    route_title='合同详情',
                    route_query={'fromAi': '1', 'tab': 'projects', 'contractNo': contract.contract_no},
                    open_page_label='打开合同详情',
                    open_dialog_label='弹窗查看模具',
                    table_name='mold',
                ),
            )
            summary = cls._summarize_related_molds(contract_row, molds)
            return cls._maybe_append_raw(summary, {'contract': contract_row, 'molds': mold_rows}, include_raw)

        @tool
        async def contract_related_parts(
            contract_id: int | str | None = None,
            contract_no: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """查询合同相关零件。"""
            contract = await cls._resolve_contract(query_db, contract_id=contract_id, contract_no=contract_no)
            contract_row = cls._contract_row(contract)
            molds = await cls._get_molds_by_projects(query_db, await cls._get_projects_by_contract(query_db, contract))
            parts = await cls._get_parts_by_molds(query_db, molds)
            part_rows = [cls._part_row(item) for item in parts]
            record_ui_action(
                query_db,
                build_query_result_action(
                    title='合同相关零件',
                    summary_text=f"已整理合同 {contract.contract_no or contract.id} 关联的零件，可先在弹窗查看，再打开合同详情页回到项目链路继续追踪。",
                    preview_rows=part_rows,
                    table_columns=part_columns(),
                    route_path=f'/system/contract-detail/index/{contract.id}',
                    route_title='合同详情',
                    route_query={'fromAi': '1', 'tab': 'projects', 'contractNo': contract.contract_no},
                    open_page_label='打开合同详情',
                    open_dialog_label='弹窗查看零件',
                    table_name='part',
                ),
            )
            summary = cls._summarize_related_parts(contract_row, parts)
            return cls._maybe_append_raw(summary, {'contract': contract_row, 'parts': part_rows}, include_raw)

        @tool
        async def contract_progress_summary(
            contract_id: int | str | None = None,
            contract_no: str | None = None,
            include_raw: bool = False,
        ) -> str:
            """汇总合同进度。"""
            contract = await cls._resolve_contract(query_db, contract_id=contract_id, contract_no=contract_no)
            contract_row = cls._contract_row(contract)
            progress_row = await cls._build_progress_row(query_db, contract)
            record_ui_action(
                query_db,
                build_contract_tab_query_action(
                    contract_row=contract_row,
                    title='合同进度概览',
                    summary_text=f"已整理合同 {contract.contract_no or contract.id} 的项目、模具、零件和付款执行情况，可打开合同详情页继续查看。",
                    preview_rows=[progress_row],
                    table_columns=progress_columns(),
                    tab='projects',
                    table_name='contract_progress',
                ),
            )
            summary = cls._summarize_progress_row(contract_row, progress_row)
            return cls._maybe_append_raw(summary, {'contract': contract_row, 'progress': progress_row}, include_raw)

        @tool
        async def project_to_contract(project_id: int | str | None = None, project_no: str | None = None, include_raw: bool = False) -> str:
            """根据项目反查所属合同。"""
            project = await cls._resolve_project(query_db, project_id=project_id, project_no=project_no)
            contract = await cls._resolve_contract_from_project(query_db, project)
            project_row = cls._project_row(project)
            contract_row = cls._contract_row(contract)
            record_ui_action(
                query_db,
                build_contract_detail_action(contract_row, title='项目所属合同', summary_text=f"已根据项目 {project.project_no or project.id} 反查到所属合同，可打开合同详情继续查看。", tab='projects'),
            )
            summary = cls._summarize_trace('项目', project.project_no or project.id, contract_row, [project.project_no, contract.contract_no])
            return cls._maybe_append_raw(summary, {'project': project_row, 'contract': contract_row}, include_raw)

        @tool
        async def mold_to_contract(mold_id: int | str | None = None, mold_no: str | None = None, include_raw: bool = False) -> str:
            """根据模具反查所属合同。"""
            mold = await cls._resolve_mold(query_db, mold_id=mold_id, mold_no=mold_no)
            project = await cls._resolve_project_from_mold(query_db, mold)
            contract = await cls._resolve_contract_from_project(query_db, project)
            mold_row = cls._mold_row(mold)
            project_row = cls._project_row(project)
            contract_row = cls._contract_row(contract)
            record_ui_action(
                query_db,
                build_contract_detail_action(contract_row, title='模具所属合同', summary_text=f"已通过模具 {mold.mold_no or mold.id} -> 项目 {project.project_no or project.id} 反查到所属合同，可打开合同详情继续查看。", tab='projects'),
            )
            summary = cls._summarize_trace('模具', mold.mold_no or mold.id, contract_row, [mold.mold_no, project.project_no, contract.contract_no])
            return cls._maybe_append_raw(summary, {'mold': mold_row, 'project': project_row, 'contract': contract_row}, include_raw)

        @tool
        async def part_to_contract(part_id: int | str | None = None, part_no: str | None = None, include_raw: bool = False) -> str:
            """根据零件反查所属合同。"""
            part = await cls._resolve_part(query_db, part_id=part_id, part_no=part_no)
            mold = await cls._resolve_mold_from_part(query_db, part)
            project = await cls._resolve_project_from_mold(query_db, mold)
            contract = await cls._resolve_contract_from_project(query_db, project)
            part_row = cls._part_row(part)
            mold_row = cls._mold_row(mold)
            project_row = cls._project_row(project)
            contract_row = cls._contract_row(contract)
            record_ui_action(
                query_db,
                build_contract_detail_action(contract_row, title='零件所属合同', summary_text=f"已通过零件 {part.part_no or part.id} -> 模具 {mold.mold_no or mold.id} -> 项目 {project.project_no or project.id} 反查到所属合同，可打开合同详情继续查看。", tab='projects'),
            )
            summary = cls._summarize_trace('零件', part.part_no or part.id, contract_row, [part.part_no, mold.mold_no, project.project_no, contract.contract_no])
            return cls._maybe_append_raw(summary, {'part': part_row, 'mold': mold_row, 'project': project_row, 'contract': contract_row}, include_raw)

        return [
            list_contract_domain_capabilities,
            contract_query,
            contract_detail,
            contract_related_projects,
            contract_changes,
            contract_payment_plans,
            contract_payment_records,
            contract_related_molds,
            contract_related_parts,
            contract_progress_summary,
            project_to_contract,
            mold_to_contract,
            part_to_contract,
        ]

    @classmethod
    def build_fallback_ui_actions(cls, user_message: str) -> list[dict[str, Any]]:
        message = str(user_message or '').strip()
        if any(token in message for token in ('新增', '创建', '录入', '添加')):
            return [EntityActionRuntimeService.build_create_action('contract', {})]
        if any(token in message for token in ('项目', '模具', '零件', '变更', '付款', '进度')):
            return [build_contract_management_action(title='打开合同域入口', summary_text='已为你定位到合同管理页，可进入具体合同详情查看关联项目、变更记录、付款明细和合同进度。')]
        return [build_contract_management_action()]

    @classmethod
    def build_fallback_ui_actions(cls, user_message: str) -> list[dict[str, Any]]:
        message = str(user_message or '').strip()
        if any(token in message for token in ('新增', '创建', '录入', '新建')):
            return [EntityActionRuntimeService.build_create_action('contract', {})]
        if (
            any(token in message for token in ('查询', '查看', '搜索', '检索'))
            and '合同' in message
            and not any(token in message for token in ('全部', '所有', '全量'))
            and not any(token in message for token in ('编号', '名称', '供应商', '状态', 'ID', 'id', ':', '：'))
        ):
            return [build_contract_query_prompt_action()]
        if any(token in message for token in ('项目', '模具', '零件', '变更', '付款', '进度')):
            return [
                build_contract_management_action(
                    title='合同数据导航',
                    summary_text='已为你定位到合同管理页面，可继续查看项目、模具、零件、变更记录、付款计划或综合进度。',
                )
            ]
        return [build_contract_management_action()]

    @classmethod
    async def _resolve_contract(
        cls, query_db: AsyncSession, contract_id: int | str | None = None, contract_no: str | None = None
    ) -> Contract:
        normalized_id, normalized_no = cls._coerce_identifier_pair(contract_id, contract_no)
        contract = await ContractDao.get_contract_by_id(query_db, normalized_id) if normalized_id is not None else None
        if not contract and normalized_no:
            contract = await ContractDao.get_contract_by_no(query_db, normalized_no)
        if not contract:
            raise ServiceException(message='未找到对应合同，请提供准确的合同ID或合同编号')
        return contract

    @classmethod
    async def _resolve_project(
        cls, query_db: AsyncSession, project_id: int | str | None = None, project_no: str | None = None
    ) -> Project:
        normalized_id, normalized_no = cls._coerce_identifier_pair(project_id, project_no)
        project = await ProjectDao.get_project_by_id(query_db, normalized_id) if normalized_id is not None else None
        if not project and normalized_no:
            project = await ProjectDao.get_project_by_project_no(query_db, normalized_no)
        if not project:
            raise ServiceException(message='未找到对应项目，请提供准确的项目ID或项目编号')
        return project

    @classmethod
    async def _resolve_mold(
        cls, query_db: AsyncSession, mold_id: int | str | None = None, mold_no: str | None = None
    ) -> Mold:
        normalized_id, normalized_no = cls._coerce_identifier_pair(mold_id, mold_no)
        mold = await MoldDao.get_mold_by_id(query_db, normalized_id) if normalized_id is not None else None
        if not mold and normalized_no:
            mold = (await query_db.execute(select(Mold).where(Mold.mold_no == normalized_no, Mold.is_deleted == 0))).scalars().first()
        if not mold:
            raise ServiceException(message='未找到对应模具，请提供准确的模具ID或模具编号')
        return mold

    @classmethod
    async def _resolve_part(
        cls, query_db: AsyncSession, part_id: int | str | None = None, part_no: str | None = None
    ) -> Part:
        normalized_id, normalized_no = cls._coerce_identifier_pair(part_id, part_no)
        part = await PartDao.get_part_by_id(query_db, normalized_id) if normalized_id is not None else None
        if not part and normalized_no:
            part = await PartDao.get_part_by_part_no_any(query_db, normalized_no)
        if not part:
            raise ServiceException(message='未找到对应零件，请提供准确的零件ID或零件编号')
        return part

    @classmethod
    async def _resolve_contract_from_project(cls, query_db: AsyncSession, project: Project) -> Contract:
        if project.contract_id is not None:
            contract = await ContractDao.get_contract_by_id(query_db, int(project.contract_id))
            if contract:
                return contract
        if project.contract_no:
            contract = await ContractDao.get_contract_by_no(query_db, str(project.contract_no))
            if contract:
                return contract
        raise ServiceException(message='该项目未成功关联到合同')

    @classmethod
    async def _resolve_project_from_mold(cls, query_db: AsyncSession, mold: Mold) -> Project:
        if mold.project_id is not None:
            project = await ProjectDao.get_project_by_id(query_db, int(mold.project_id))
            if project:
                return project
        if mold.project_no:
            project = await ProjectDao.get_project_by_project_no(query_db, str(mold.project_no))
            if project:
                return project
        raise ServiceException(message='该模具未成功关联到项目')

    @classmethod
    async def _resolve_mold_from_part(cls, query_db: AsyncSession, part: Part) -> Mold:
        if part.mold_id is not None:
            mold = await MoldDao.get_mold_by_id(query_db, int(part.mold_id))
            if mold:
                return mold
        if part.mold_no:
            mold = (await query_db.execute(select(Mold).where(Mold.mold_no == part.mold_no, Mold.is_deleted == 0))).scalars().first()
            if mold:
                return mold
        raise ServiceException(message='该零件未成功关联到模具')

    @classmethod
    async def _get_projects_by_contract(cls, query_db: AsyncSession, contract: Contract) -> list[Project]:
        return await ProjectDao.get_projects_by_contracts(query_db, contract_ids=[int(contract.id)] if contract.id is not None else None, contract_nos=[str(contract.contract_no)] if contract.contract_no else None)

    @classmethod
    async def _get_molds_by_projects(cls, query_db: AsyncSession, projects: list[Project]) -> list[Mold]:
        project_ids = [int(item.id) for item in projects if item.id is not None]
        return await MoldDao.get_molds_by_project_ids(query_db, project_ids) if project_ids else []

    @classmethod
    async def _get_parts_by_molds(cls, query_db: AsyncSession, molds: list[Mold]) -> list[Part]:
        mold_ids = [int(item.id) for item in molds if item.id is not None]
        return await PartDao.get_parts_by_mold_ids(query_db, mold_ids) if mold_ids else []

    @classmethod
    async def _query_contract_rows(cls, query_db: AsyncSession, filters: dict[str, Any], limit: int, order_by: str | None) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit or 10), 100))
        query = select(Contract)
        if filters.get('id') is not None:
            query = query.where(Contract.id == filters['id'])
        if filters.get('contract_no'):
            query = query.where(Contract.contract_no.like(f"%{filters['contract_no']}%"))
        if filters.get('contract_name'):
            query = query.where(Contract.contract_name.like(f"%{filters['contract_name']}%"))
        if filters.get('supplier_name'):
            query = query.where(Contract.supplier_name.like(f"%{filters['supplier_name']}%"))
        if filters.get('status') is not None:
            query = query.where(Contract.status == filters['status'])
        query = query.order_by(Contract.id.asc() if str(order_by or '').strip().lower() == 'id asc' else Contract.id.desc()).limit(safe_limit)
        result = await query_db.execute(query)
        return [cls._contract_row(item) for item in result.scalars().all()]

    @classmethod
    async def _build_progress_row(cls, query_db: AsyncSession, contract: Contract) -> dict[str, Any]:
        projects = await cls._get_projects_by_contract(query_db, contract)
        molds = await cls._get_molds_by_projects(query_db, projects)
        parts = await cls._get_parts_by_molds(query_db, molds)
        plans = await ContractService.get_payment_plan_list_services(query_db, int(contract.id))
        records = await ContractService.get_payment_record_list_services(query_db, int(contract.id))
        completed_projects = sum(1 for item in projects if cls._to_int(getattr(item, 'status', None)) == 5)
        completed_molds = sum(1 for item in molds if str(item.status or '').lower() == 'completed')
        completed_parts = sum(1 for item in parts if str(item.status or '').lower() == 'completed')
        total_nodes = 0
        total_project_progress = 0
        for project in projects:
            if project.id is None:
                continue
            nodes = await ProjectNodeDao.get_nodes_by_project_id(query_db, int(project.id))
            total_nodes += len(nodes)
            total_project_progress += sum(int(getattr(node, 'progress', 0) or 0) for node in nodes)
        total_items = len(projects) + len(molds)
        node_progress = int(total_project_progress / total_nodes) if total_nodes else 0
        mold_progress = int((completed_molds / len(molds)) * 100) if molds else 0
        progress = int(node_progress * (len(projects) / total_items) + mold_progress * (len(molds) / total_items)) if total_items else {1: 10, 2: 60, 3: 100, 4: 100, 5: 100}.get(cls._to_int(contract.status), 0)
        return {
            'contract_no': contract.contract_no,
            'project_count': len(projects),
            'completed_projects': completed_projects,
            'mold_count': len(molds),
            'completed_molds': completed_molds,
            'part_count': len(parts),
            'completed_parts': completed_parts,
            'payment_plan_count': len(plans),
            'payment_record_count': len(records),
            'planned_payment_amount': sum(cls._to_decimal(item.payment_amount) for item in plans),
            'actual_payment_amount': sum(cls._to_decimal(item.payment_amount) for item in records),
            'progress': progress,
            'project_status_distribution': dict(Counter(cls._to_int(getattr(item, 'status', None)) or 0 for item in projects)),
        }

    @classmethod
    def _normalize_contract_filters(cls, filters: dict[str, Any] | None) -> dict[str, Any]:
        if filters is None:
            return {}
        if not isinstance(filters, dict):
            raise ServiceException(message='filters 必须是对象')
        alias_map = {'id': 'id', 'contractId': 'id', 'contract_id': 'id', 'contractNo': 'contract_no', 'contract_no': 'contract_no', 'contractName': 'contract_name', 'contract_name': 'contract_name', 'supplierName': 'supplier_name', 'supplier_name': 'supplier_name', 'status': 'status'}
        normalized: dict[str, Any] = {}
        for key, value in filters.items():
            next_key = alias_map.get(str(key), str(key))
            if next_key == 'id':
                normalized_id, normalized_no = cls._coerce_identifier_pair(value, None)
                if normalized_id is not None:
                    normalized['id'] = normalized_id
                elif normalized_no and 'contract_no' not in normalized:
                    normalized['contract_no'] = normalized_no
                continue
            normalized[next_key] = cls._to_int(value) if next_key == 'status' else cls._normalize_text(value)
        return {key: value for key, value in normalized.items() if value not in (None, '')}

    @classmethod
    def _contract_row(cls, contract: Contract | dict[str, Any]) -> dict[str, Any]:
        normalized = ContractService._sanitize_contract_item(contract)
        return SnakeCaseUtil.transform_result(normalized)

    @classmethod
    def _project_row(cls, project: Project | dict[str, Any]) -> dict[str, Any]:
        if isinstance(project, dict):
            return dict(project)
        return {'id': project.id, 'project_no': project.project_no, 'project_name': project.project_name, 'project_type': project.project_type, 'contract_id': project.contract_id, 'contract_no': project.contract_no, 'status': project.status, 'start_date': project.start_date, 'end_date': project.end_date}

    @classmethod
    def _mold_row(cls, mold: Mold | dict[str, Any]) -> dict[str, Any]:
        if isinstance(mold, dict):
            return dict(mold)
        return {'id': mold.id, 'mold_no': mold.mold_no, 'mold_name': mold.mold_name, 'project_id': mold.project_id, 'project_no': mold.project_no, 'status': mold.status, 'quantity': mold.quantity, 'completed_quantity': mold.completed_quantity}

    @classmethod
    def _part_row(cls, part: Part | dict[str, Any]) -> dict[str, Any]:
        if isinstance(part, dict):
            return dict(part)
        return {'id': part.id, 'part_no': part.part_no, 'part_name': part.part_name, 'mold_id': part.mold_id, 'mold_no': part.mold_no, 'category': part.category, 'status': part.status, 'quantity': part.quantity}

    @classmethod
    def _summarize_contract_rows(cls, rows: list[dict[str, Any]], filters: dict[str, Any]) -> str:
        if not rows:
            return f'未找到符合条件的合同。当前筛选条件: {filters or "无"}。'
        lines = [f'共找到 {len(rows)} 条合同记录。']
        for index, row in enumerate(rows[:5], start=1):
            lines.append(f"{index}. 合同编号 {row.get('contract_no') or '-'}，合同名称 {row.get('contract_name') or '-'}，供应商 {row.get('supplier_name') or '-'}，状态 {cls._contract_status_text(row.get('status'))}。")
        if len(rows) > 5:
            lines.append(f'其余 {len(rows) - 5} 条可通过结果面板继续查看。')
        return '\n'.join(lines)

    @classmethod
    def _summarize_contract_rows(cls, rows: list[dict[str, Any]], filters: dict[str, Any]) -> str:
        if not rows:
            return f"未查询到符合条件的合同数据，筛选条件：{filters or '未提供'}。"

        lines = [f"共找到 {len(rows)} 条合同记录。"]
        for index, row in enumerate(rows, start=1):
            lines.append(
                f"{index}. 合同编号 {row.get('contract_no') or '-'}，"
                f"合同名称 {row.get('contract_name') or '-'}，"
                f"供应商 {row.get('supplier_name') or '-'}，"
                f"状态 {cls._contract_status_text(row.get('status'))}。"
            )
        lines.append("以上为本次返回的全部合同结果，弹窗内也会同步展示全部数据，并支持按字段继续筛选。")
        return '\n'.join(lines)

    @classmethod
    def _summarize_contract_detail(cls, row: dict[str, Any]) -> str:
        return '\n'.join([f"合同 {row.get('contract_no') or row.get('id') or '-'} 的基本信息如下:", f"合同名称: {row.get('contract_name') or '-'}", f"供应商: {row.get('supplier_name') or '-'}", f"合同类型: {cls._contract_type_text(row.get('contract_type'))}", f"合同金额: {cls._format_money(row.get('contract_amount'))}", f"签署日期: {cls._format_date(row.get('sign_date'))}", f"当前状态: {cls._contract_status_text(row.get('status'))}"])

    @classmethod
    def _summarize_related_projects(cls, contract_row: dict[str, Any], projects: list[Project]) -> str:
        if not projects:
            return f"合同 {contract_row.get('contract_no') or contract_row.get('id') or '-'} 当前未查询到关联项目。"
        status_counter = Counter(cls._project_status_text(getattr(item, 'status', None)) for item in projects)
        lines = [f"合同 {contract_row.get('contract_no') or '-'} 共关联 {len(projects)} 个项目。", '项目状态分布: ' + '，'.join(f'{key} {value} 个' for key, value in status_counter.items())]
        for index, item in enumerate(projects[:5], start=1):
            lines.append(f"{index}. 项目 {item.project_no or '-'}，名称 {item.project_name or '-'}，类型 {cls._project_type_text(item.project_type)}，状态 {cls._project_status_text(item.status)}。")
        return '\n'.join(lines)

    @classmethod
    def _summarize_change_rows(cls, contract_row: dict[str, Any], change_rows: list[dict[str, Any]]) -> str:
        if not change_rows:
            return f"合同 {contract_row.get('contract_no') or '-'} 当前没有变更记录。"
        total_amount = sum(cls._to_decimal(item.get('change_amount')) for item in change_rows)
        lines = [f"合同 {contract_row.get('contract_no') or '-'} 共找到 {len(change_rows)} 条变更记录。", f"变更金额合计: {cls._format_money(total_amount)}。"]
        for index, item in enumerate(change_rows[:5], start=1):
            lines.append(f"{index}. {cls._change_type_text(item.get('change_type'))}，日期 {cls._format_date(item.get('change_date'))}，金额 {cls._format_money(item.get('change_amount'))}，原因 {item.get('change_reason') or '-'}。")
        return '\n'.join(lines)

    @classmethod
    def _summarize_payment_plan_rows(cls, contract_row: dict[str, Any], plan_rows: list[dict[str, Any]]) -> str:
        if not plan_rows:
            return f"合同 {contract_row.get('contract_no') or '-'} 当前没有付款计划。"
        total_amount = sum(cls._to_decimal(item.get('payment_amount')) for item in plan_rows)
        lines = [f"合同 {contract_row.get('contract_no') or '-'} 共配置 {len(plan_rows)} 个付款阶段。", f"计划付款金额合计: {cls._format_money(total_amount)}。"]
        for index, item in enumerate(plan_rows[:5], start=1):
            ratio = item.get('payment_ratio')
            lines.append(f"{index}. 阶段 {item.get('stage_order') or index}，{item.get('payment_stage') or '-'}，比例 {f'{ratio}%' if ratio not in (None, '') else '-'}，金额 {cls._format_money(item.get('payment_amount'))}。")
        return '\n'.join(lines)

    @classmethod
    def _summarize_payment_record_rows(cls, contract_row: dict[str, Any], payment_rows: list[dict[str, Any]]) -> str:
        if not payment_rows:
            return f"合同 {contract_row.get('contract_no') or '-'} 当前没有付款记录。"
        total_amount = sum(cls._to_decimal(item.get('payment_amount')) for item in payment_rows)
        lines = [f"合同 {contract_row.get('contract_no') or '-'} 共记录 {len(payment_rows)} 笔付款。", f"累计付款金额: {cls._format_money(total_amount)}。"]
        for index, item in enumerate(payment_rows[:5], start=1):
            lines.append(f"{index}. 付款单号 {item.get('payment_no') or '-'}，日期 {cls._format_date(item.get('payment_date'))}，金额 {cls._format_money(item.get('payment_amount'))}，状态 {item.get('status') or '-'}。")
        return '\n'.join(lines)

    @classmethod
    def _summarize_related_molds(cls, contract_row: dict[str, Any], molds: list[Mold]) -> str:
        if not molds:
            return f"合同 {contract_row.get('contract_no') or '-'} 当前未查询到关联模具。"
        completed = sum(1 for item in molds if str(item.status or '').lower() == 'completed')
        lines = [f"合同 {contract_row.get('contract_no') or '-'} 共关联 {len(molds)} 个模具，其中已完成 {completed} 个。"]
        for index, item in enumerate(molds[:5], start=1):
            lines.append(f"{index}. 模具 {item.mold_no or '-'}，名称 {item.mold_name or '-'}，项目 {item.project_no or '-'}，状态 {item.status or '-'}。")
        return '\n'.join(lines)

    @classmethod
    def _summarize_related_parts(cls, contract_row: dict[str, Any], parts: list[Part]) -> str:
        if not parts:
            return f"合同 {contract_row.get('contract_no') or '-'} 当前未查询到关联零件。"
        completed = sum(1 for item in parts if str(item.status or '').lower() == 'completed')
        lines = [f"合同 {contract_row.get('contract_no') or '-'} 共关联 {len(parts)} 个零件，其中已完成 {completed} 个。"]
        for index, item in enumerate(parts[:5], start=1):
            lines.append(f"{index}. 零件 {item.part_no or '-'}，名称 {item.part_name or '-'}，模具 {item.mold_no or '-'}，状态 {item.status or '-'}。")
        return '\n'.join(lines)

    @classmethod
    def _summarize_progress_row(cls, contract_row: dict[str, Any], progress_row: dict[str, Any]) -> str:
        distribution = progress_row.get('project_status_distribution') or {}
        distribution_text = '，'.join(f'{cls._project_status_text(key)} {value} 个' for key, value in distribution.items()) or '暂无项目状态数据'
        return '\n'.join([f"合同 {contract_row.get('contract_no') or '-'} 当前综合进度约 {progress_row.get('progress', 0)}%。", f"项目: {progress_row.get('project_count', 0)} 个，已完成 {progress_row.get('completed_projects', 0)} 个。", f"模具: {progress_row.get('mold_count', 0)} 个，已完成 {progress_row.get('completed_molds', 0)} 个。", f"零件: {progress_row.get('part_count', 0)} 个，已完成 {progress_row.get('completed_parts', 0)} 个。", f"付款计划/记录: {progress_row.get('payment_plan_count', 0)} / {progress_row.get('payment_record_count', 0)}，计划金额 {cls._format_money(progress_row.get('planned_payment_amount'))}，实际付款 {cls._format_money(progress_row.get('actual_payment_amount'))}。", f"项目状态分布: {distribution_text}。"])

    @classmethod
    def _summarize_trace(cls, source_title: str, source_id: Any, contract_row: dict[str, Any], chain_items: list[Any]) -> str:
        return '\n'.join([f"已根据{source_title} {source_id or '-'} 反查到所属合同 {contract_row.get('contract_no') or contract_row.get('id') or '-'}。", f"追踪链路: {' -> '.join(str(item) for item in chain_items if item) or '-'}。", f"合同名称: {contract_row.get('contract_name') or '-'}", f"供应商: {contract_row.get('supplier_name') or '-'}", f"合同状态: {cls._contract_status_text(contract_row.get('status'))}"])

    @classmethod
    def _maybe_append_raw(cls, summary: str, payload: Any, include_raw: bool) -> str:
        return f'{summary}\n\n原始数据(JSON):\n{EntityActionBuilder.json_dumps(payload)}' if include_raw else summary

    @classmethod
    def _to_decimal(cls, value: Any) -> Decimal:
        if value in (None, ''):
            return Decimal('0')
        return value if isinstance(value, Decimal) else Decimal(str(value))

    @classmethod
    def _format_money(cls, value: Any) -> str:
        return format(cls._to_decimal(value), 'f')

    @classmethod
    def _format_date(cls, value: Any) -> str:
        if value in (None, ''):
            return '-'
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d')
        if isinstance(value, date):
            return value.isoformat()
        return str(value)[:10]

    @classmethod
    def _normalize_text(cls, value: Any) -> str | None:
        text = str(value).strip() if value not in (None, '') else ''
        return text or None

    @classmethod
    def _coerce_identifier_pair(
        cls, raw_id: Any, raw_code: Any
    ) -> tuple[int | None, str | None]:
        normalized_id = cls._to_int(raw_id)
        normalized_code = cls._normalize_text(raw_code)
        if normalized_code:
            return normalized_id, normalized_code

        fallback_code = cls._normalize_text(raw_id)
        if normalized_id is None and fallback_code:
            return None, fallback_code
        return normalized_id, None

    @classmethod
    def _to_int(cls, value: Any) -> int | None:
        if value in (None, ''):
            return None
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        text = str(value).strip()
        if not text:
            return None
        try:
            return int(text)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _contract_type_text(cls, value: Any) -> str:
        return {1: '采购合同', 2: '销售合同', 3: '外协承揽合同', 4: '其他合同'}.get(cls._to_int(value), '-')

    @classmethod
    def _contract_status_text(cls, value: Any) -> str:
        return {1: '草稿', 2: '审批中', 3: '已生效', 4: '已完成', 5: '已终止'}.get(cls._to_int(value), '-')

    @classmethod
    def _project_status_text(cls, value: Any) -> str:
        return {1: '待启动', 2: '进行中', 3: '暂停', 4: '终止', 5: '完成'}.get(cls._to_int(value), '-')

    @classmethod
    def _project_type_text(cls, value: Any) -> str:
        return {1: '新模开发', 2: '备模制作', 3: '模具改模', 4: '其他'}.get(cls._to_int(value), '-')

    @classmethod
    def _change_type_text(cls, value: Any) -> str:
        return {1: '金额调整', 2: '日期变更', 3: '条款修改', 4: '其他', 5: '项目变更'}.get(cls._to_int(value), '其他')
