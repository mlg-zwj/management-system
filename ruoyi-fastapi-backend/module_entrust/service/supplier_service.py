"""
委外加工 — 加工方管理 Service
"""
from types import SimpleNamespace

from sqlalchemy import func, or_, select, delete as sa_delete
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.partner_do import Partner
from module_entrust.entity.do.entrust_do import (
    EntrustSupplier, EntrustSupplierCapability, EntrustProcessCode,
    EntrustCategoryProcessMapping,
    EntrustInvitation, EntrustQuotation, EntrustOutsourceOrder,
)
from module_entrust.entity.vo.entrust_vo import (
    SupplierCreate, SupplierUpdate, SupplierQuery, SupplierResponse,
)
from module_admin.entity.do.user_do import SysUser, SysUserRole
from utils.pwd_util import PwdUtil

# 加工方角色ID
PROCESSOR_ROLE_ID = 103
DEFAULT_PASSWORD = 'admin123'


class SupplierService:
    """加工方/供应商管理服务"""

    @staticmethod
    async def resolve_supplier_for_user(
        db: AsyncSession,
        user_id: int | None,
        partner_id: int | None = None,
    ) -> EntrustSupplier | SimpleNamespace | None:
        """Resolve the processor supplier linked to a login user.

        Newer processor accounts are linked through sys_user.partner_id, while
        older data used entrust_suppliers.user_id directly. Prefer the direct
        relation and fall back to partner_id so imported/stale supplier.user_id
        values do not hide processor data.
        """
        if user_id:
            supplier = (await db.execute(
                select(EntrustSupplier).where(EntrustSupplier.user_id == user_id)
            )).scalar_one_or_none()
            if supplier:
                return supplier

        if not partner_id and user_id:
            user = (await db.execute(
                select(SysUser).where(SysUser.user_id == user_id)
            )).scalar_one_or_none()
            partner_id = user.partner_id if user else None

        if partner_id:
            supplier = (await db.execute(
                select(EntrustSupplier).where(
                    EntrustSupplier.id == partner_id,
                    EntrustSupplier.status == 'active',
                )
            )).scalar_one_or_none()
            if supplier:
                return supplier

            partner = (await db.execute(
                select(Partner).where(
                    Partner.id == partner_id,
                    Partner.status == 'active',
                    or_(Partner.is_deleted == 0, Partner.is_deleted.is_(None)),
                )
            )).scalar_one_or_none()
            if partner:
                return SimpleNamespace(
                    id=partner.id,
                    name=partner.partner_name,
                    contact_name=partner.contact_name,
                    contact_phone=partner.contact_phone,
                    status=partner.status,
                )

        return None

    @staticmethod
    async def _load_capability_names_map(db: AsyncSession, supplier_ids: list[int]) -> dict[int, str]:
        """批量查询加工方能力标签名称（用于列表展示）"""
        if not supplier_ids:
            return {}
        caps = (await db.execute(
            select(EntrustSupplierCapability).where(
                EntrustSupplierCapability.supplier_id.in_(supplier_ids)
            )
        )).scalars().all()
        if not caps:
            return {}
        code_ids = {c.process_code_id for c in caps if c.process_code_id}
        code_map: dict[int, str] = {}
        if code_ids:
            code_rows = (await db.execute(
                select(EntrustProcessCode).where(EntrustProcessCode.id.in_(code_ids))
            )).scalars().all()
            code_map = {r.id: r.name for r in code_rows}
        names_by_supplier: dict[int, list[str]] = {}
        for c in caps:
            name = code_map.get(c.process_code_id) if c.process_code_id else c.process_name
            if not name:
                continue
            names_by_supplier.setdefault(c.supplier_id, []).append(name)
        return {sid: '、'.join(names) for sid, names in names_by_supplier.items()}

    @staticmethod
    async def _enrich_response(
        db: AsyncSession,
        supplier: EntrustSupplier,
        capability_names_map: dict[int, str] | None = None,
    ) -> SupplierResponse:
        """给响应补充关联用户名与能力标签"""
        resp = SupplierResponse.model_validate(supplier)
        if capability_names_map is not None:
            resp.capability_names = capability_names_map.get(supplier.id) or ''
        else:
            cap_map = await SupplierService._load_capability_names_map(db, [supplier.id])
            resp.capability_names = cap_map.get(supplier.id) or ''
        if supplier.user_id:
            user_stmt = select(SysUser).where(SysUser.user_id == supplier.user_id)
            user = (await db.execute(user_stmt)).scalar_one_or_none()
            if user:
                resp.link_username = user.user_name
        return resp

    @staticmethod
    async def get_supplier_list(db: AsyncSession, query: SupplierQuery):
        stmt = select(EntrustSupplier).where(EntrustSupplier.id > 0)
        if query.name:
            stmt = stmt.where(EntrustSupplier.name.ilike(f'%{query.name}%'))
        if query.category:
            # 支持多分类存储（如 快丝/中丝）时按单项筛选
            stmt = stmt.where(EntrustSupplier.category.ilike(f'%{query.category}%'))
        if query.status:
            stmt = stmt.where(EntrustSupplier.status == query.status)
        if hasattr(query, 'supplier_type') and query.supplier_type:
            stmt = stmt.where(EntrustSupplier.supplier_type == query.supplier_type)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await db.execute(count_stmt)).scalar()

        offset = (query.page_num - 1) * query.page_size
        stmt = stmt.order_by(EntrustSupplier.created_at.desc()).offset(offset).limit(query.page_size)
        result = (await db.execute(stmt)).scalars().all()

        supplier_ids = [r.id for r in result]
        capability_names_map = await SupplierService._load_capability_names_map(db, supplier_ids)
        rows = []
        for r in result:
            rows.append(await SupplierService._enrich_response(db, r, capability_names_map))
        return rows, total

    @staticmethod
    async def get_supplier_detail(db: AsyncSession, supplier_id: int):
        stmt = select(EntrustSupplier).where(EntrustSupplier.id == supplier_id)
        result = (await db.execute(stmt)).scalar_one_or_none()
        if not result:
            return None
        return await SupplierService._enrich_response(db, result)

    @staticmethod
    async def _create_link_user(db: AsyncSession, username: str, password: str, nick_name: str):
        """创建加工方登录账号并分配加工方角色，返回 user_id"""
        # 检查用户名是否重复
        exists = (await db.execute(
            select(SysUser).where(SysUser.user_name == username)
        )).scalar_one_or_none()
        if exists:
            raise ServiceException(message=f'用户名 {username} 已存在')

        hashed = PwdUtil.get_password_hash(password)
        user = SysUser(
            user_name=username,
            nick_name=nick_name,
            password=hashed,
            status='0',
            del_flag='0',
        )
        db.add(user)
        await db.flush()
        # 分配加工方角色
        user_role = SysUserRole(user_id=user.user_id, role_id=PROCESSOR_ROLE_ID)
        db.add(user_role)
        await db.flush()
        return user.user_id

    @staticmethod
    async def create_supplier(db: AsyncSession, data: SupplierCreate, user_id: int):
        exists = (await db.execute(
            select(EntrustSupplier.id).where(EntrustSupplier.name == data.name)
        )).scalar_one_or_none()
        if exists:
            raise ServiceException(message=f'加工方名称「{data.name}」已存在，请更换名称或在列表中修改/删除后重试')

        link_user_id = None
        if data.link_username:
            pwd = data.link_password or DEFAULT_PASSWORD
            link_user_id = await SupplierService._create_link_user(
                db, data.link_username, pwd, data.name
            )

        supplier = EntrustSupplier(
            name=data.name,
            supplier_type=data.supplier_type or 'processor',
            category=data.category,
            province=data.province,
            city=data.city,
            district=data.district,
            address=data.address,
            legal_rep=data.legal_rep,
            contact_name=data.contact_name,
            contact_phone=data.contact_phone,
            contact_email=data.contact_email,
            credit_code=data.credit_code,
            bank_name=data.bank_name,
            bank_account=data.bank_account,
            bank_account_name=data.bank_account_name,
            rating=data.rating,
            base_price=data.base_price,
            contract_amount=data.contract_amount,
            contract_start=data.contract_start,
            contract_end=data.contract_end,
            signed_at=data.signed_at,
            status='active',
            remark=data.remark,
            created_by=user_id,
            user_id=link_user_id,
        )
        db.add(supplier)
        await db.flush()
        # 根据分类自动同步能力
        if supplier.category:
            await SupplierService.sync_capabilities_from_category(db, supplier.id, supplier.category)
        await db.commit()
        await db.refresh(supplier)
        return await SupplierService._enrich_response(db, supplier)

    @staticmethod
    async def update_supplier(db: AsyncSession, supplier_id: int, data: SupplierUpdate):
        stmt = select(EntrustSupplier).where(EntrustSupplier.id == supplier_id)
        supplier = (await db.execute(stmt)).scalar_one_or_none()
        if not supplier:
            return None

        # exclude_none=False 确保前端明确传入的空字符串也能清空字段
        update_data = data.model_dump(exclude_unset=True, exclude_none=False)

        # 处理关联账号（单独逻辑）
        link_username = update_data.pop('link_username', None)
        link_password = update_data.pop('link_password', None)

        if link_username and not supplier.user_id:
            pwd = link_password or DEFAULT_PASSWORD
            new_user_id = await SupplierService._create_link_user(
                db, link_username, pwd, supplier.name
            )
            supplier.user_id = new_user_id

        # 应用所有其他字段更新
        for k, v in update_data.items():
            if hasattr(supplier, k):
                setattr(supplier, k, v)

        await db.flush()
        # 分类变更时自动同步能力
        if 'category' in update_data:
            await SupplierService.sync_capabilities_from_category(
                db, supplier_id, supplier.category or ''
            )
        await db.commit()
        await db.refresh(supplier)
        return await SupplierService._enrich_response(db, supplier)

    @staticmethod
    async def delete_supplier(db: AsyncSession, supplier_id: int):
        stmt = select(EntrustSupplier).where(EntrustSupplier.id == supplier_id)
        supplier = (await db.execute(stmt)).scalar_one_or_none()
        if not supplier:
            return False

        # 1. 删除工单
        await db.execute(sa_delete(EntrustOutsourceOrder).where(EntrustOutsourceOrder.supplier_id == supplier_id))

        # 2. 找到关联的邀请，删除报价，再删邀请
        inv_ids = (await db.execute(
            select(EntrustInvitation.id).where(EntrustInvitation.supplier_id == supplier_id)
        )).scalars().all()
        if inv_ids:
            await db.execute(sa_delete(EntrustQuotation).where(EntrustQuotation.invitation_id.in_(inv_ids)))
            await db.execute(sa_delete(EntrustInvitation).where(EntrustInvitation.supplier_id == supplier_id))

        # 3. 删除能力标签
        await db.execute(sa_delete(EntrustSupplierCapability).where(EntrustSupplierCapability.supplier_id == supplier_id))

        # 4. 删除加工方
        await db.delete(supplier)
        await db.flush()
        await db.commit()
        return True

    # --- 能力标签 ---

    @staticmethod
    async def get_capabilities(db: AsyncSession, supplier_id: int):
        stmt = select(EntrustSupplierCapability).where(
            EntrustSupplierCapability.supplier_id == supplier_id
        )
        caps = (await db.execute(stmt)).scalars().all()
        if not caps:
            return []
        # 批量查名称
        code_ids = [c.process_code_id for c in caps if c.process_code_id]
        code_map = {}
        if code_ids:
            code_rows = (await db.execute(
                select(EntrustProcessCode).where(EntrustProcessCode.id.in_(code_ids))
            )).scalars().all()
            code_map = {r.id: r.name for r in code_rows}
        result = []
        for c in caps:
            result.append({
                'id': c.id,
                'process_code_id': c.process_code_id,
                'process_name': code_map.get(c.process_code_id) if c.process_code_id else c.process_name,
            })
        return result

    @staticmethod
    async def set_capabilities(db: AsyncSession, supplier_id: int, process_code_ids: list[int]):
        # 删除旧的
        await db.execute(sa_delete(EntrustSupplierCapability).where(
            EntrustSupplierCapability.supplier_id == supplier_id
        ))
        await db.flush()

        # 批量查名称（用于兼容写入 process_name）
        code_map = {}
        if process_code_ids:
            code_rows = (await db.execute(
                select(EntrustProcessCode).where(EntrustProcessCode.id.in_(process_code_ids))
            )).scalars().all()
            code_map = {r.id: r.name for r in code_rows}

        # 添加新的
        for code_id in process_code_ids:
            cap = EntrustSupplierCapability(
                supplier_id=supplier_id,
                process_code_id=code_id,
                process_name=code_map.get(code_id, ''),
            )
            db.add(cap)
        await db.flush()
        await db.commit()
        return True

    # --- 分类→能力自动同步 ---

    @staticmethod
    async def sync_capabilities_from_category(db: AsyncSession, supplier_id: int, category_str: str):
        """
        根据 category 字段自动同步能力到 entrust_supplier_capabilities 表。
        解析 category_str（按 / 分隔），查映射表获取 process_code_ids，写入能力表。
        """
        if not category_str:
            return

        # 1. 解析分类：按 / 分隔，兼容旧数据中的 、和，
        from module_entrust.utils.category_mapping_util import (
            resolve_category_part,
            split_supplier_category,
        )
        parts = split_supplier_category(category_str)
        if not parts:
            return

        # 2. 加载全部映射（含别名条目）
        mappings = (await db.execute(
            select(EntrustCategoryProcessMapping).where(
                EntrustCategoryProcessMapping.is_active == 1,
            )
        )).scalars().all()

        mapping_map: dict[str, set[int]] = {}
        for m in mappings:
            mapping_map[m.category_name] = {int(i) for i in (m.process_code_ids or []) if i is not None}

        # 3. 合并所有 process_code_ids（去重，支持别名解析）
        all_code_ids: set[int] = set()
        for part in parts:
            all_code_ids.update(resolve_category_part(part, mapping_map))

        if not all_code_ids:
            # 映射表中没找到对应工序，只清空不插入
            await db.execute(sa_delete(EntrustSupplierCapability).where(
                EntrustSupplierCapability.supplier_id == supplier_id
            ))
            await db.flush()
            return

        # 4. 查工序名称
        code_rows = (await db.execute(
            select(EntrustProcessCode).where(EntrustProcessCode.id.in_(all_code_ids))
        )).scalars().all()
        code_name_map = {r.id: r.name for r in code_rows}

        # 5. 删除旧能力记录
        await db.execute(sa_delete(EntrustSupplierCapability).where(
            EntrustSupplierCapability.supplier_id == supplier_id
        ))
        await db.flush()

        # 6. 插入新能力记录
        for code_id in sorted(all_code_ids):
            cap = EntrustSupplierCapability(
                supplier_id=supplier_id,
                process_code_id=code_id,
                process_name=code_name_map.get(code_id, ''),
            )
            db.add(cap)
        await db.flush()

    @staticmethod
    async def sync_all_suppliers_capabilities(db: AsyncSession):
        """全量同步所有供应商的能力（根据其 category 字段）"""
        suppliers = (await db.execute(
            select(EntrustSupplier)
        )).scalars().all()

        synced = 0
        for s in suppliers:
            if s.category:
                await SupplierService.sync_capabilities_from_category(db, s.id, s.category)
                synced += 1

        await db.commit()
        return synced
