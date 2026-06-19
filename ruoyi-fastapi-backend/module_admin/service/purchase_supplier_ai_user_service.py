from __future__ import annotations

import re
import sys
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.dept_dao import DeptDao
from module_admin.dao.role_dao import RoleDao
from module_admin.dao.user_dao import UserDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.role_do import SysRole
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.user_vo import UserModel, UserRoleModel
from utils.pwd_util import PwdUtil


class PurchaseSupplierAiUserService:
    """供应商 AI 会话使用的供应商账号解析与自动创建。"""

    DEFAULT_SUPPLIER_ROLE_ID = 40
    DEFAULT_SUPPLIER_DEPT_ID = 100
    DEFAULT_SUPPLIER_PASSWORD = '123456'

    @staticmethod
    def _conversation_service(conversation_service=None):
        if conversation_service is not None:
            return conversation_service
        from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService

        return PurchaseSupplierAiConversationService

    @staticmethod
    def _facade_module_attr(conversation_service, name: str, fallback):
        if conversation_service is None:
            return fallback
        module_name = getattr(conversation_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def _get_active_supplier_user(
        cls, db: AsyncSession, supplier_id: int
    ) -> SysUser | None:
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
    async def _resolve_supplier_role(cls, db: AsyncSession, *, conversation_service=None) -> SysRole:
        service = cls._conversation_service(conversation_service)
        role_dao = cls._facade_module_attr(conversation_service, 'RoleDao', RoleDao)
        role = await service._get_active_role_by_keys(db, ['supplier', 'entrust_supplier_user'])
        if role is None:
            role = await role_dao.get_role_by_id(db, service.DEFAULT_SUPPLIER_ROLE_ID)
        if role is None:
            raise ServiceException(message='Supplier role not found; cannot auto-create supplier user')
        return role

    @classmethod
    async def _resolve_supplier_dept_id(cls, db: AsyncSession, *, conversation_service=None) -> int | None:
        service = cls._conversation_service(conversation_service)
        dept_dao = cls._facade_module_attr(conversation_service, 'DeptDao', DeptDao)
        dept = await dept_dao.get_first_active_dept_by_keywords(db, ['物料供应商', '外协加工商', '供应商'])
        if dept is None:
            dept = await dept_dao.get_dept_detail_by_id(db, service.DEFAULT_SUPPLIER_DEPT_ID)
        if dept is None:
            dept = await dept_dao.get_first_active_dept(db)
        return int(dept.dept_id) if dept is not None and getattr(dept, 'dept_id', None) is not None else None

    @staticmethod
    def _supplier_user_base_name(partner: Partner) -> str:
        raw_code = str(getattr(partner, 'partner_code', None) or getattr(partner, 'id', '') or '').lower()
        normalized_code = re.sub(r'[^a-z0-9]+', '_', raw_code).strip('_') or str(getattr(partner, 'id', 'supplier'))
        return f'gys_{normalized_code}'[:30]

    @classmethod
    async def _resolve_unique_supplier_user_name(
        cls, db: AsyncSession, partner: Partner, *, conversation_service=None
    ) -> str:
        service = cls._conversation_service(conversation_service)
        user_dao = cls._facade_module_attr(conversation_service, 'UserDao', UserDao)
        base_name = service._supplier_user_base_name(partner)
        existing = await user_dao.get_user_by_info(db, UserModel(userName=base_name))
        if existing is None or int(getattr(existing, 'partner_id', 0) or 0) == int(partner.id):
            return base_name

        suffix = f'_{int(partner.id)}'
        prefix = base_name[: 30 - len(suffix)]
        candidate = f'{prefix}{suffix}'
        existing = await user_dao.get_user_by_info(db, UserModel(userName=candidate))
        if existing is None or int(getattr(existing, 'partner_id', 0) or 0) == int(partner.id):
            return candidate

        raise ServiceException(message='Auto-create supplier user failed: login account already exists')

    @classmethod
    async def _ensure_supplier_user(
        cls, db: AsyncSession, partner: Partner, *, operator_id: int | None, conversation_service=None
    ) -> SysUser:
        service = cls._conversation_service(conversation_service)
        user_dao = cls._facade_module_attr(conversation_service, 'UserDao', UserDao)
        pwd_util = cls._facade_module_attr(conversation_service, 'PwdUtil', PwdUtil)
        existing_user = await service._get_active_supplier_user(db, int(partner.id))
        if existing_user is not None:
            return existing_user

        now = datetime.now()
        role = await service._resolve_supplier_role(db)
        user_name = await service._resolve_unique_supplier_user_name(db, partner)
        dept_id = await service._resolve_supplier_dept_id(db)
        supplier_name = partner.partner_name or partner.partner_code or f'Supplier{partner.id}'
        contact_name = partner.contact_name or f'{supplier_name} contact'
        nick_name = str(contact_name)[:30]
        phone = str(partner.contact_phone or '')[:11] or None
        created_by = str(operator_id or 'admin')

        user = await user_dao.add_user_dao(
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
                password=pwd_util.get_password_hash(service.DEFAULT_SUPPLIER_PASSWORD),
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
        await user_dao.add_user_role_dao(db, UserRoleModel(userId=user.user_id, roleId=role.role_id))
        return user
