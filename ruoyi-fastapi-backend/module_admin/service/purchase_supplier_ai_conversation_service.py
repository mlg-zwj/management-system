from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.dept_dao import DeptDao
from module_admin.dao.role_dao import RoleDao
from module_admin.dao.user_dao import UserDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import (
    PurchaseRequestSplitGroup,
    PurchaseRequestSplitGroupDetail,
)
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate
from module_admin.entity.do.role_do import SysRole
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiConversationMessageModel,
    ProcurementAiConversationSendMessageModel,
    PurchaseSupplierAiConversationModel,
    PurchaseSupplierAiConversationPageQueryModel,
    PurchaseSupplierAiConversationResolveModel,
    PurchaseSupplierAiConversationStatusModel,
)
from module_admin.entity.vo.user_vo import UserModel, UserRoleModel
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.pwd_util import PwdUtil


class PurchaseSupplierAiConversationService:
    VALID_STAGES = {'decision', 'order', 'direct_order'}
    DEFAULT_SUPPLIER_DEPT_ID = 118
    DEFAULT_SUPPLIER_ROLE_ID = 40
    DEFAULT_SUPPLIER_PASSWORD = '123456'

    @classmethod
    def _normalize_stage(cls, stage: str | None) -> str:
        normalized = (stage or 'order').strip()
        if normalized not in cls.VALID_STAGES:
            raise ServiceException(message='采购会话阶段不正确')
        return normalized

    @classmethod
    async def _get_order(cls, db: AsyncSession, order_id: int) -> PurchaseOrder:
        result = await db.execute(
            select(PurchaseOrder).where(PurchaseOrder.id == int(order_id), PurchaseOrder.is_deleted == 0)
        )
        order = result.scalars().first()
        if not order:
            raise ServiceException(message='采购订单不存在')
        return order

    @classmethod
    async def _get_group(cls, db: AsyncSession, group_id: int) -> PurchaseRequestSplitGroup:
        result = await db.execute(
            select(PurchaseRequestSplitGroup).where(
                PurchaseRequestSplitGroup.id == int(group_id),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
        )
        group = result.scalars().first()
        if not group:
            raise ServiceException(message='采购决策分组不存在')
        return group

    @classmethod
    async def _get_partner(cls, db: AsyncSession, supplier_id: int) -> Partner:
        result = await db.execute(select(Partner).where(Partner.id == int(supplier_id), Partner.is_deleted == 0))
        partner = result.scalars().first()
        if not partner:
            raise ServiceException(message='供应商不存在')
        if not partner.partner_code:
            raise ServiceException(message='供应商缺少编码，无法调用采购 AI 服务')
        return partner

    @classmethod
    async def _get_active_supplier_user(cls, db: AsyncSession, supplier_id: int) -> SysUser | None:
        result = await db.execute(
            select(SysUser)
            .where(
                SysUser.partner_id == int(supplier_id),
                SysUser.status == '0',
                SysUser.del_flag == '0',
            )
            .order_by(SysUser.user_id)
        )
        return result.scalars().first()

    @classmethod
    async def _get_active_role_by_keys(cls, db: AsyncSession, role_keys: list[str]) -> SysRole | None:
        result = await db.execute(
            select(SysRole)
            .where(
                SysRole.role_key.in_(role_keys),
                SysRole.status == '0',
                SysRole.del_flag == '0',
            )
            .order_by(SysRole.role_sort, SysRole.role_id)
        )
        return result.scalars().first()

    @classmethod
    async def _resolve_supplier_role(cls, db: AsyncSession) -> SysRole:
        role = await cls._get_active_role_by_keys(db, ['supplier', 'entrust_supplier_user'])
        if role is None:
            role = await RoleDao.get_role_by_id(db, cls.DEFAULT_SUPPLIER_ROLE_ID)
        if role is None:
            raise ServiceException(message='Supplier role not found; cannot auto-create supplier user')
        return role

    @classmethod
    async def _resolve_supplier_dept_id(cls, db: AsyncSession) -> int | None:
        dept = await DeptDao.get_first_active_dept_by_keywords(db, ['物料供应商', '外协加工商', '供应商'])
        if dept is None:
            dept = await DeptDao.get_dept_detail_by_id(db, cls.DEFAULT_SUPPLIER_DEPT_ID)
        if dept is None:
            dept = await DeptDao.get_first_active_dept(db)
        return int(dept.dept_id) if dept is not None and getattr(dept, 'dept_id', None) is not None else None

    @staticmethod
    def _supplier_user_base_name(partner: Partner) -> str:
        raw_code = str(getattr(partner, 'partner_code', None) or getattr(partner, 'id', '') or '').lower()
        normalized_code = re.sub(r'[^a-z0-9]+', '_', raw_code).strip('_') or str(getattr(partner, 'id', 'supplier'))
        return f'gys_{normalized_code}'[:30]

    @classmethod
    async def _resolve_unique_supplier_user_name(cls, db: AsyncSession, partner: Partner) -> str:
        base_name = cls._supplier_user_base_name(partner)
        existing = await UserDao.get_user_by_info(db, UserModel(userName=base_name))
        if existing is None or int(getattr(existing, 'partner_id', 0) or 0) == int(partner.id):
            return base_name

        suffix = f'_{int(partner.id)}'
        prefix = base_name[: 30 - len(suffix)]
        candidate = f'{prefix}{suffix}'
        existing = await UserDao.get_user_by_info(db, UserModel(userName=candidate))
        if existing is None or int(getattr(existing, 'partner_id', 0) or 0) == int(partner.id):
            return candidate

        raise ServiceException(message='Auto-create supplier user failed: login account already exists')

    @classmethod
    async def _ensure_supplier_user(cls, db: AsyncSession, partner: Partner, *, operator_id: int | None) -> SysUser:
        existing_user = await cls._get_active_supplier_user(db, int(partner.id))
        if existing_user is not None:
            return existing_user

        now = datetime.now()
        role = await cls._resolve_supplier_role(db)
        user_name = await cls._resolve_unique_supplier_user_name(db, partner)
        dept_id = await cls._resolve_supplier_dept_id(db)
        supplier_name = partner.partner_name or partner.partner_code or f'Supplier{partner.id}'
        contact_name = partner.contact_name or f'{supplier_name} contact'
        nick_name = str(contact_name)[:30]
        phone = str(partner.contact_phone or '')[:11] or None
        created_by = str(operator_id or 'admin')

        user = await UserDao.add_user_dao(
            db,
            UserModel(
                deptId=dept_id,
                userName=user_name,
                nickName=nick_name,
                partnerId=int(partner.id),
                partnerName=supplier_name,
                userType='00',
                phonenumber=phone,
                sex='0',
                avatar='',
                password=PwdUtil.get_password_hash(cls.DEFAULT_SUPPLIER_PASSWORD),
                status='0',
                delFlag='0',
                pwdUpdateDate=now,
                createBy=created_by,
                createTime=now,
                updateBy=created_by,
                updateTime=now,
                remark='Auto-created for supplier chat, initial password 123456',
            ),
        )
        await UserDao.add_user_role_dao(db, UserRoleModel(userId=user.user_id, roleId=role.role_id))
        return user

    @classmethod
    async def _assert_group_supplier(cls, db: AsyncSession, group_id: int, supplier_id: int) -> None:
        candidate = await db.execute(
            select(PurchaseRequestGroupSupplierCandidate.id).where(
                PurchaseRequestGroupSupplierCandidate.split_group_id == int(group_id),
                PurchaseRequestGroupSupplierCandidate.partner_id == int(supplier_id),
            )
        )
        if candidate.scalar_one_or_none() is None:
            group = await cls._get_group(db, group_id)
            if int(group.supplier_id or 0) == int(supplier_id):
                return
            candidates = await PurchaseDecisionService._get_or_rebuild_group_candidates(db, int(group_id), group)
            for item in candidates:
                partner_id = getattr(item, 'partner_id', None)
                if partner_id is not None and int(partner_id) == int(supplier_id):
                    return
            if int(group.supplier_id or 0) != int(supplier_id):
                raise ServiceException(message='该供应商不属于当前采购决策分组')

    @classmethod
    async def resolve_services(
        cls,
        db: AsyncSession,
        payload: PurchaseSupplierAiConversationResolveModel,
        *,
        operator_id: int | None,
    ) -> PurchaseSupplierAiConversationModel:
        stage = cls._normalize_stage(payload.biz_stage)
        context = await cls._build_context(db, payload, stage)
        await cls._ensure_supplier_user(db, context['partner'], operator_id=operator_id)
        if stage == 'direct_order':
            external_order = await ProcurementAiAdapter.resolve_direct_order_session(
                supplier_code=context['supplier_code'],
                supplier_name=context['supplier_name'],
                request_key=context['request_key'],
                external_inquiry_id=context['external_inquiry_id'],
                category=context['category'],
                contact_phone=context.get('contact_phone'),
                delivery_due_at=context.get('delivery_due_at'),
                items=context['items'],
            )
        else:
            external_order = await ProcurementAiAdapter.resolve_order_session(
                supplier_code=context['supplier_code'],
                supplier_name=context['supplier_name'],
                request_key=context['request_key'],
                external_inquiry_id=context['external_inquiry_id'],
                category=context['category'],
                contact_phone=context.get('contact_phone'),
                delivery_due_at=context.get('delivery_due_at'),
                items=context['items'],
            )
        return cls._map_external_order(external_order, context)

    @classmethod
    async def list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierAiConversationPageQueryModel,
        *,
        supplier_id: int | None = None,
        is_page: bool = True,
    ) -> PageModel[PurchaseSupplierAiConversationModel] | list[PurchaseSupplierAiConversationModel]:
        supplier_code: str | None = None
        local_context: dict[str, Any] = {'biz_stage': query_object.biz_stage or 'order'}

        bound_supplier_id = supplier_id or query_object.supplier_id
        if bound_supplier_id:
            partner = await cls._get_partner(db, int(bound_supplier_id))
            supplier_code = partner.partner_code
            local_context.update(
                {
                    'supplier_id': int(partner.id),
                    'supplier_code': supplier_code,
                    'supplier_name': partner.partner_name,
                }
            )

        external_inquiry_id: str | None = None
        if query_object.order_id:
            order = await cls._get_order(db, int(query_object.order_id))
            external_inquiry_id = order.order_no
            local_context.update(
                {
                    'biz_stage': 'order',
                    'order_id': int(order.id),
                    'order_no': order.order_no,
                    'supplier_id': int(order.partner_id) if order.partner_id else local_context.get('supplier_id'),
                    'supplier_name': order.partner_name,
                }
            )
            if not supplier_code and order.partner_id:
                partner = await cls._get_partner(db, int(order.partner_id))
                supplier_code = partner.partner_code
                local_context.update({'supplier_code': supplier_code})
        elif query_object.group_id:
            group = await cls._get_group(db, int(query_object.group_id))
            external_inquiry_id = group.group_no
            local_context.update(
                {
                    'biz_stage': 'decision',
                    'group_id': int(group.id),
                    'group_no': group.group_no,
                    'order_id': int(group.order_id) if group.order_id else None,
                    'order_no': group.order_no,
                    'supplier_name': group.supplier_name,
                }
            )

        rows = await ProcurementAiAdapter.list_orders(
            supplier_code=supplier_code,
            external_inquiry_id=external_inquiry_id,
        )
        models = [cls._map_external_order(row, local_context) for row in rows]
        models = cls._filter_models(models, query_object)
        if not is_page:
            return models
        page_num = max(int(query_object.page_num or 1), 1)
        page_size = max(int(query_object.page_size or 10), 1)
        start = (page_num - 1) * page_size
        page_rows = models[start : start + page_size]
        return PageModel(
            rows=page_rows,
            pageNum=page_num,
            pageSize=page_size,
            total=len(models),
            hasNext=start + page_size < len(models),
        )

    @classmethod
    async def detail_services(
        cls, db: AsyncSession, conversation_id: str, *, supplier_id: int | None = None
    ) -> PurchaseSupplierAiConversationModel:
        supplier_code = None
        local_context: dict[str, Any] = {}
        if supplier_id is not None:
            partner = await cls._get_partner(db, supplier_id)
            supplier_code = partner.partner_code
            local_context.update(
                {
                    'supplier_id': int(partner.id),
                    'supplier_code': supplier_code,
                    'supplier_name': partner.partner_name,
                }
            )
        rows = await ProcurementAiAdapter.list_orders(supplier_code=supplier_code)
        for row in rows:
            session_id = cls._value(row, 'session_id', 'sessionId')
            if str(session_id or '') == str(conversation_id):
                return cls._map_external_order(row, local_context)
        raise ServiceException(message='采购 AI 会话不存在或无权访问')

    @classmethod
    async def update_status_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        payload: PurchaseSupplierAiConversationStatusModel,
        *,
        operator_id: int | None,
    ) -> PurchaseSupplierAiConversationModel:
        del db, conversation_id, payload, operator_id
        raise ServiceException(message='会话状态由采购 AI 服务维护，本系统不单独更新')

    @classmethod
    async def list_message_services(
        cls, db: AsyncSession, conversation_id: str, *, supplier_id: int | None = None
    ) -> list[ProcurementAiConversationMessageModel]:
        await cls.detail_services(db, conversation_id, supplier_id=supplier_id)
        return await ProcurementAiAdapter.list_messages(conversation_id)

    @classmethod
    async def send_message_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        payload: ProcurementAiConversationSendMessageModel,
        *,
        operator_id: int,
        operator_name: str | None,
        operator_role: str,
        supplier_id: int | None = None,
    ) -> ProcurementAiConversationMessageModel:
        await cls.detail_services(db, conversation_id, supplier_id=supplier_id)
        return await ProcurementAiAdapter.send_message(
            external_session_id=conversation_id,
            sender={
                'userId': operator_id,
                'userName': operator_name,
                'role': operator_role,
            },
            content=payload.content,
            attachments=payload.attachments,
        )

    @classmethod
    async def _build_context(
        cls, db: AsyncSession, payload: PurchaseSupplierAiConversationResolveModel, stage: str
    ) -> dict[str, Any]:
        if stage == 'order':
            if not payload.order_id:
                raise ServiceException(message='订单会话缺少采购订单ID')
            order = await cls._get_order(db, payload.order_id)
            supplier_id = int(payload.supplier_id or order.partner_id or 0)
            if not supplier_id:
                raise ServiceException(message='采购订单未绑定供应商')
            if int(order.partner_id or 0) != supplier_id:
                raise ServiceException(message='供应商与采购订单不匹配')
            partner = await cls._get_partner(db, supplier_id)
            return {
                'biz_stage': 'order',
                'order_id': int(order.id),
                'order_no': order.order_no,
                'supplier_id': int(partner.id),
                'supplier_code': partner.partner_code,
                'supplier_name': order.partner_name or partner.partner_name,
                'partner': partner,
                'external_inquiry_id': order.order_no,
                'request_key': f'{order.order_no}-{partner.partner_code}',
                'category': partner.category_name or 'hardware',
                'contact_phone': partner.contact_phone,
                'delivery_due_at': order.expected_date,
                'items': await cls._build_order_items(db, int(order.id)),
            }

        if not payload.group_id:
            raise ServiceException(message='决策会话缺少拆单组ID')
        if not payload.supplier_id:
            raise ServiceException(message='决策会话缺少供应商ID')
        group = await cls._get_group(db, payload.group_id)
        supplier_id = int(payload.supplier_id)
        await cls._assert_group_supplier(db, int(group.id), supplier_id)
        partner = await cls._get_partner(db, supplier_id)
        items = (
            await cls._build_group_priced_items(db, group, supplier_id)
            if stage == 'direct_order'
            else await cls._build_group_items(db, int(group.id))
        )
        return {
            'biz_stage': stage if stage == 'direct_order' else 'decision',
            'group_id': int(group.id),
            'group_no': group.group_no,
            'order_id': int(group.order_id) if group.order_id else None,
            'order_no': group.order_no,
            'supplier_id': int(partner.id),
            'supplier_code': partner.partner_code,
            'supplier_name': partner.partner_name,
            'partner': partner,
            'external_inquiry_id': group.group_no,
            'request_key': f'{group.group_no}-{partner.partner_code}-direct'
            if stage == 'direct_order'
            else f'{group.group_no}-{partner.partner_code}',
            'category': group.category_name or partner.category_name or 'hardware',
            'contact_phone': partner.contact_phone,
            'delivery_due_at': group.delivery_date,
            'items': items,
        }

    @classmethod
    async def _build_order_items(cls, db: AsyncSession, order_id: int) -> list[dict[str, Any]]:
        result = await db.execute(select(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == int(order_id)))
        details = result.scalars().all()
        return [
            {
                'lineNo': str(index + 1),
                'partName': detail.material_name or detail.part_name or detail.material_no or f'物料{index + 1}',
                'spec': detail.specification or detail.material_mark or '',
                'quantity': cls._number(detail.quantity, default=1),
                'unit': detail.unit or '件',
            }
            for index, detail in enumerate(details)
        ] or [{'lineNo': '1', 'partName': '采购物料', 'spec': '', 'quantity': 1, 'unit': '件'}]

    @classmethod
    async def _build_group_items(cls, db: AsyncSession, group_id: int) -> list[dict[str, Any]]:
        result = await db.execute(
            select(PurchaseRequestSplitGroupDetail).where(PurchaseRequestSplitGroupDetail.group_id == int(group_id))
        )
        details = result.scalars().all()
        return [
            {
                'lineNo': str(index + 1),
                'partName': detail.material_name or detail.part_name or detail.material_no or f'物料{index + 1}',
                'spec': detail.specification or detail.material_mark or '',
                'quantity': cls._number(detail.group_quantity, default=1),
                'unit': '件',
            }
            for index, detail in enumerate(details)
        ] or [{'lineNo': '1', 'partName': '采购物料', 'spec': '', 'quantity': 1, 'unit': '件'}]

    @classmethod
    async def _build_group_priced_items(
        cls, db: AsyncSession, group: PurchaseRequestSplitGroup, supplier_id: int
    ) -> list[dict[str, Any]]:
        result = await db.execute(
            select(PurchaseRequestSplitGroupDetail).where(PurchaseRequestSplitGroupDetail.group_id == int(group.id))
        )
        details = result.scalars().all()
        pricing_payload = await PurchaseDecisionService._resolve_group_pricing(
            db,
            group,
            details,
            preview_supplier_id=int(supplier_id),
        )
        priced_rows = pricing_payload.get('detail_rows', [])
        if not priced_rows or any(item.get('unit_price') is None for item in priced_rows):
            raise ServiceException(message='该供应商当前没有完整价格，请先走询价流程')
        return [
            {
                'lineNo': str(index + 1),
                'partName': item.get('material_name') or item.get('part_name') or item.get('material_no') or f'物料{index + 1}',
                'spec': item.get('specification') or item.get('material_mark') or '',
                'quantity': cls._number(item.get('group_quantity'), default=1),
                'unit': '件',
                'unitPrice': cls._number(item.get('unit_price'), default=0),
            }
            for index, item in enumerate(priced_rows)
        ]

    @classmethod
    def _map_external_order(
        cls, external_order: dict[str, Any], context: dict[str, Any] | None = None
    ) -> PurchaseSupplierAiConversationModel:
        context = context or {}
        session_id = cls._value(external_order, 'session_id', 'sessionId')
        supplier_code = cls._value(external_order, 'supplier_code', 'supplierCode') or context.get('supplier_code')
        external_inquiry_id = cls._value(external_order, 'external_inquiry_id', 'externalInquiryId') or context.get(
            'external_inquiry_id'
        )
        return PurchaseSupplierAiConversationModel(
            id=str(session_id) if session_id else None,
            biz_stage=context.get('biz_stage') or 'order',
            group_id=context.get('group_id'),
            group_no=context.get('group_no') if context.get('biz_stage') in {'decision', 'direct_order'} else None,
            order_id=context.get('order_id'),
            order_no=context.get('order_no') or external_inquiry_id,
            supplier_id=context.get('supplier_id'),
            supplier_code=supplier_code,
            supplier_name=cls._value(external_order, 'supplier_name', 'supplierName') or context.get('supplier_name'),
            external_provider=ProcurementAiAdapter.PROVIDER,
            external_session_id=str(session_id) if session_id else None,
            external_order_id=str(cls._value(external_order, 'id')) if cls._value(external_order, 'id') else None,
            external_inquiry_id=external_inquiry_id,
            request_key=cls._value(external_order, 'request_key', 'requestKey'),
            status=cls._value(external_order, 'status') or 'unknown',
            created_at=cls._parse_datetime(cls._value(external_order, 'created_at', 'createdAt')),
            updated_at=cls._parse_datetime(cls._value(external_order, 'updated_at', 'updatedAt')),
        )

    @classmethod
    def _filter_models(
        cls,
        models: list[PurchaseSupplierAiConversationModel],
        query_object: PurchaseSupplierAiConversationPageQueryModel,
    ) -> list[PurchaseSupplierAiConversationModel]:
        result = models
        if query_object.status:
            result = [item for item in result if item.status == query_object.status]
        if query_object.keyword:
            keyword = query_object.keyword.lower()
            result = [
                item
                for item in result
                if keyword
                in ' '.join(
                    [
                        item.order_no or '',
                        item.group_no or '',
                        item.supplier_code or '',
                        item.supplier_name or '',
                        item.external_session_id or '',
                    ]
                ).lower()
            ]
        return result

    @classmethod
    def _value(cls, payload: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            if key in payload:
                return payload.get(key)
        return None

    @classmethod
    def _number(cls, value: Any, *, default: float) -> float:
        if value is None:
            return default
        if isinstance(value, Decimal):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @classmethod
    def _parse_datetime(cls, value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if not value:
            return None
        try:
            return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        except ValueError:
            return None
