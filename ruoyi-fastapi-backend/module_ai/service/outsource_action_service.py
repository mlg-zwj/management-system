from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.outsource_action_vo import OutsourceAiActionRequestModel
from module_entrust.entity.do.entrust_do import (
    EntrustInvitation,
    EntrustMold,
    EntrustOutsourceRequest,
    EntrustPart,
    EntrustProcessMethod,
    EntrustProject,
    EntrustUploadBatch,
)
from module_entrust.service.match_service import MatchService
from module_entrust.service.upload_service import UploadService

PROJECT_NO_RE = re.compile(r'(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])', re.I)


class OutsourceActionService:
    """ERP-gated outsource project decision and inquiry actions."""

    PROJECT_STATUS_LABELS = {
        'drafted': '草稿',
        'pending_decision': '待决策',
        'confirmed': '已确认',
        'in_progress': '进行中',
        'completed': '已完成',
    }

    @classmethod
    async def run_action(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if not request.confirm:
            return cls._result(
                request,
                status='confirmation_required',
                message='委外写操作需要 confirm=true 才会执行。',
            )

        project = await cls._resolve_project(
            db,
            project_no=request.project_no,
            project_id=request.project_id,
            question=request.question,
        )
        if project is None:
            return cls._result(
                request,
                status='missing_project',
                message='请在消息里带上委外项目编号，例如 E26-0001。',
            )

        if request.action == 'submit_decision':
            return await cls._submit_decision(db, request, project)
        if request.action == 'batch_inquiry':
            return await cls._batch_inquiry(db, request, project, current_user)
        return cls._result(request, status='unsupported_action', message='不支持的委外动作。')

    @classmethod
    async def query_match_suppliers(
        cls,
        db: AsyncSession,
        *,
        project_no: str | None = None,
        project_id: int | None = None,
        question: str | None = None,
    ) -> dict[str, Any]:
        project = await cls._resolve_project(
            db,
            project_no=project_no,
            project_id=project_id,
            question=question,
        )
        if project is None:
            return {
                'status': 'missing_project',
                'message': '请在消息里带上委外项目编号，例如 E26-0001。',
                'project': None,
                'matchResult': None,
            }

        match_result = await MatchService.match_suppliers(db, int(project.id))
        return {
            'status': 'ok',
            'message': '已获取候选加工商匹配结果。',
            'project': cls._project_summary(project),
            'matchResult': match_result,
        }

    @classmethod
    async def _submit_decision(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject,
    ) -> dict[str, Any]:
        if str(project.status or '') not in {'drafted', 'pending_decision'}:
            status_label = cls.PROJECT_STATUS_LABELS.get(str(project.status or ''), str(project.status or ''))
            return cls._result(
                request,
                status='invalid_status',
                message=f'项目 {project.project_no} 当前状态为「{status_label}」，不能重复决策。',
                project=cls._project_summary(project),
            )

        batch = (
            await db.execute(
                select(EntrustUploadBatch).where(EntrustUploadBatch.project_id == project.id)
            )
        ).scalar_one_or_none()

        project.status = 'confirmed'
        project.confirmed_at = datetime.now()
        project.drawing_status = 'splitting'
        await db.flush()

        if batch:
            await UploadService.background_ensure_drawings(batch.id, int(project.id))
            try:
                await UploadService.refresh_batch_prices(db, batch.id)
            except Exception:
                pass
        else:
            await UploadService.background_ensure_project_drawings(int(project.id))

        await db.commit()
        await db.refresh(project)
        cls._run_match_background(int(project.id))

        return cls._result(
            request,
            status='ok',
            message=(
                f'已对项目 {project.project_no} 完成决策。系统正在后台拆图、核算价格并匹配加工商，'
                '稍后可再查询加工商匹配结果。'
            ),
            project=cls._project_summary(project),
            nextStep='list_match_suppliers',
        )

    @classmethod
    async def _batch_inquiry(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if str(project.status or '') in {'drafted', 'pending_decision'}:
            return cls._result(
                request,
                status='invalid_status',
                message=f'项目 {project.project_no} 尚未决策，请先完成项目决策。',
                project=cls._project_summary(project),
            )

        match_result = await MatchService.match_suppliers(db, int(project.id))
        supplier_ids = list(dict.fromkeys(int(item) for item in (request.supplier_ids or []) if item))
        if not supplier_ids:
            supplier_ids = cls._pick_inquiry_supplier_ids(match_result, request.max_suppliers)
        if not supplier_ids:
            return cls._result(
                request,
                status='no_suppliers',
                message=(
                    f'项目 {project.project_no} 暂无可询价的匹配加工商。'
                    '请确认项目已拆图/匹配完成，或在项目管理页手动选择加工方。'
                ),
                project=cls._project_summary(project),
                matchResult=match_result,
            )

        scope_items = await cls._build_scope_items(db, int(project.id))
        inquiry_title = (request.title or '').strip() or f'询价-{project.project_no}-{project.name or ""}'[:255]
        deadline = request.deadline or (date.today() + timedelta(days=7))

        inquiry = EntrustOutsourceRequest(
            project_id=int(project.id),
            title=inquiry_title,
            scope_json=scope_items,
            deadline=deadline,
            status='sent',
            created_by=current_user.user.user_id if current_user.user else 0,
        )
        db.add(inquiry)
        await db.flush()

        now = datetime.now()
        invited_names: list[str] = []
        supplier_name_map = cls._supplier_name_map(match_result)
        for supplier_id in supplier_ids:
            db.add(
                EntrustInvitation(
                    request_id=inquiry.id,
                    supplier_id=supplier_id,
                    status='sent',
                    sent_at=now,
                )
            )
            invited_names.append(supplier_name_map.get(supplier_id, f'加工方#{supplier_id}'))

        await db.commit()
        await db.refresh(inquiry)

        return cls._result(
            request,
            status='ok',
            message=(
                f'已向项目 {project.project_no} 的 {len(supplier_ids)} 家加工方发送询价：'
                + '、'.join(invited_names[:8])
                + (' 等' if len(invited_names) > 8 else '')
                + f'。截止报价日期：{deadline}。'
            ),
            project=cls._project_summary(project),
            inquiry={
                'inquiryId': inquiry.id,
                'title': inquiry.title,
                'status': inquiry.status,
                'deadline': deadline.isoformat(),
                'supplierIds': supplier_ids,
                'supplierNames': invited_names,
            },
            matchResult=match_result,
        )

    @classmethod
    async def _resolve_project(
        cls,
        db: AsyncSession,
        *,
        project_no: str | None,
        project_id: int | None,
        question: str | None,
    ) -> EntrustProject | None:
        normalized_no = str(project_no or '').strip()
        if not normalized_no and question:
            match = PROJECT_NO_RE.search(question)
            if match:
                normalized_no = match.group(0).upper()

        if project_id is not None:
            project = (
                await db.execute(select(EntrustProject).where(EntrustProject.id == int(project_id)))
            ).scalar_one_or_none()
            if project is not None:
                return project

        if normalized_no:
            project = (
                await db.execute(
                    select(EntrustProject).where(EntrustProject.project_no.ilike(normalized_no))
                )
            ).scalar_one_or_none()
            if project is not None:
                return project
        return None

    @classmethod
    async def _build_scope_items(cls, db: AsyncSession, project_id: int) -> list[dict[str, Any]]:
        parts = (await db.execute(select(EntrustPart).where(EntrustPart.project_id == project_id))).scalars().all()
        pm_rows = (await db.execute(select(EntrustProcessMethod))).scalars().all()
        pm_map = {row.id: row.name for row in pm_rows}
        molds = (await db.execute(select(EntrustMold).where(EntrustMold.project_id == project_id))).scalars().all()
        mold_map = {row.id: row for row in molds}
        from module_entrust.service.drawing_service import normalize_mold_code

        scope_items: list[dict[str, Any]] = []
        for part in parts:
            mold_code = ''
            if part.mold_id and part.mold_id in mold_map:
                mold_code = normalize_mold_code(mold_map[part.mold_id].name or '')
            elif molds:
                mold_code = normalize_mold_code(molds[0].name or '')
            item = {
                'part_id': part.id,
                'part_no': part.part_no,
                'part_name': part.part_name,
                'qty': part.qty,
                'material': part.material,
                'mold_code': mold_code,
                'length_val': cls._float_or_none(getattr(part, 'length_val', None)),
                'width_val': cls._float_or_none(getattr(part, 'width_val', None)),
                'thickness_val': cls._float_or_none(
                    getattr(part, 'thickness_val', None) or getattr(part, 'height_val', None)
                ),
                'spec': part.spec,
            }
            if part.process_method_ids:
                item['processes'] = [pm_map.get(pid, str(pid)) for pid in part.process_method_ids]
            scope_items.append(item)
        return scope_items

    @classmethod
    def _pick_inquiry_supplier_ids(cls, match_result: dict[str, Any], max_suppliers: int) -> list[int]:
        picked: list[int] = []
        groups = match_result.get('groups') if isinstance(match_result.get('groups'), dict) else {}
        for group_key in ('A', 'B', 'C'):
            for row in groups.get(group_key, []) or []:
                if not isinstance(row, dict):
                    continue
                supplier_id = row.get('supplier_id')
                if supplier_id in (None, ''):
                    continue
                if row.get('inquiry_status') in {'sent', 'draft_quoted'}:
                    continue
                if row.get('has_effective_order'):
                    continue
                picked.append(int(supplier_id))
                if len(picked) >= max_suppliers:
                    return picked
        return picked

    @classmethod
    def _supplier_name_map(cls, match_result: dict[str, Any]) -> dict[int, str]:
        mapping: dict[int, str] = {}
        groups = match_result.get('groups') if isinstance(match_result.get('groups'), dict) else {}
        for group_key in ('A', 'B', 'C'):
            for row in groups.get(group_key, []) or []:
                if not isinstance(row, dict):
                    continue
                supplier_id = row.get('supplier_id')
                if supplier_id is None:
                    continue
                mapping[int(supplier_id)] = str(row.get('supplier_name') or f'加工方#{supplier_id}')
        return mapping

    @classmethod
    def _project_summary(cls, project: EntrustProject) -> dict[str, Any]:
        status = str(project.status or '')
        return {
            'id': project.id,
            'projectNo': project.project_no,
            'name': project.name,
            'status': status,
            'statusLabel': cls.PROJECT_STATUS_LABELS.get(status, status),
            'drawingStatus': project.drawing_status,
        }

    @classmethod
    def _float_or_none(cls, value: Any) -> float | None:
        return float(value) if value is not None else None

    @classmethod
    def _run_match_background(cls, project_id: int) -> None:
        from module_entrust.controller.project_controller import _run_background_in_thread

        _run_background_in_thread(project_id)

    @classmethod
    def _result(
        cls,
        request: OutsourceAiActionRequestModel,
        *,
        status: str,
        message: str,
        **extra: Any,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'action': request.action,
            'status': status,
            'message': message,
            'projectNo': request.project_no,
            'projectId': request.project_id,
        }
        payload.update(extra)
        return payload
