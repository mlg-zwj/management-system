from collections.abc import Iterable, Sequence

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.role_do import SysRole, SysRoleMenu
from module_admin.entity.do.menu_do import SysMenu
from module_admin.entity.do.user_do import SysUser, SysUserRole


class NotificationRecipientService:
    """Resolve notification recipients from business roles and partner bindings."""

    PURCHASE_ROLE_KEYS = {
        'purchase_user',
        'purchase_staff',
        'purchaser',
        'purchase_manager',
        'purchase_supervisor',
        'admin',
    }
    WAREHOUSE_ROLE_KEYS = {
        'warehouse',
        'warehouse_user',
        'warehouse_staff',
        'warehouse_manager',
        'entrust_warehouse_user',
        'admin',
    }
    SCHEDULING_ROLE_KEYS = {
        'entrust_production_user',
        'production_planner',
        'planner',
        'scheduling_planner',
        'admin',
    }
    SUPPLIER_ROLE_KEYS = {'supplier', 'supplier_user', 'entrust_supplier', 'entrust_supplier_user'}
    PROCESSOR_ROLE_KEYS = {'processor', 'outsource_processor', 'machining_vendor', 'entrust_processor'}

    @classmethod
    def normalize_user_ids(cls, values: Iterable[int | str | None] | None) -> list[int]:
        normalized: set[int] = set()
        for value in values or []:
            try:
                if value not in (None, ''):
                    normalized.add(int(value))
            except (TypeError, ValueError):
                continue
        return sorted(user_id for user_id in normalized if user_id > 0)

    @classmethod
    async def resolve_user_ids(
        cls,
        db: AsyncSession,
        *,
        user_ids: Iterable[int | str | None] | None = None,
        role_keys: Iterable[str | None] | None = None,
        partner_ids: Iterable[int | str | None] | None = None,
        partner_role_keys: Iterable[str | None] | None = None,
        menu_perms: Iterable[str | None] | None = None,
        include_admin: bool = False,
    ) -> list[int]:
        resolved = set(cls.normalize_user_ids(user_ids))

        role_key_set = cls._normalize_text_set(role_keys)
        partner_id_set = set(cls.normalize_user_ids(partner_ids))
        partner_role_key_set = cls._normalize_text_set(partner_role_keys)
        menu_perm_set = cls._normalize_text_set(menu_perms)

        if role_key_set or menu_perm_set or include_admin:
            resolved.update(
                await cls._resolve_by_roles_or_menus(
                    db,
                    role_keys=role_key_set,
                    menu_perms=menu_perm_set,
                    include_admin=include_admin,
                )
            )

        if partner_id_set:
            resolved.update(
                await cls._resolve_by_partner(
                    db,
                    partner_ids=partner_id_set,
                    role_keys=partner_role_key_set,
                )
            )

        return sorted(resolved)

    @classmethod
    async def resolve_purchase_recipient_ids(
        cls,
        db: AsyncSession,
        *,
        extra_user_ids: Iterable[int | str | None] | None = None,
    ) -> list[int]:
        return await cls.resolve_user_ids(
            db,
            user_ids=extra_user_ids,
            role_keys=cls.PURCHASE_ROLE_KEYS,
            include_admin=True,
        )

    @classmethod
    async def resolve_warehouse_recipient_ids(
        cls,
        db: AsyncSession,
        *,
        extra_user_ids: Iterable[int | str | None] | None = None,
    ) -> list[int]:
        return await cls.resolve_user_ids(
            db,
            user_ids=extra_user_ids,
            role_keys=cls.WAREHOUSE_ROLE_KEYS,
            menu_perms={'warehouse:inbound:list', 'purchase:supplierDelivery:query'},
            include_admin=True,
        )

    @classmethod
    async def resolve_scheduling_recipient_ids(
        cls,
        db: AsyncSession,
        *,
        extra_user_ids: Iterable[int | str | None] | None = None,
    ) -> list[int]:
        return await cls.resolve_user_ids(
            db,
            user_ids=extra_user_ids,
            role_keys=cls.SCHEDULING_ROLE_KEYS,
            menu_perms={'scheduling:order:list'},
            include_admin=True,
        )

    @classmethod
    async def resolve_supplier_partner_user_ids(cls, db: AsyncSession, partner_id: int | None) -> list[int]:
        return await cls.resolve_user_ids(
            db,
            partner_ids=[partner_id],
            partner_role_keys=cls.SUPPLIER_ROLE_KEYS,
        )

    @classmethod
    async def resolve_processor_partner_user_ids(cls, db: AsyncSession, partner_id: int | None) -> list[int]:
        resolved = set(
            await cls.resolve_user_ids(
                db,
                partner_ids=[partner_id],
                partner_role_keys=cls.PROCESSOR_ROLE_KEYS,
            )
        )
        resolved.update(await cls._resolve_entrust_supplier_linked_user_ids(db, partner_id))
        return sorted(resolved)

    @classmethod
    async def _resolve_by_roles_or_menus(
        cls,
        db: AsyncSession,
        *,
        role_keys: set[str],
        menu_perms: set[str],
        include_admin: bool,
    ) -> Sequence[int]:
        conditions = []
        if role_keys:
            conditions.append(SysRole.role_key.in_(role_keys))
        if menu_perms:
            conditions.append(SysMenu.perms.in_(menu_perms))
        if include_admin:
            conditions.append(SysUser.user_id == 1)
        if not conditions:
            return []

        rows = (
            await db.execute(
                select(SysUser.user_id)
                .select_from(SysUser)
                .outerjoin(SysUserRole, SysUserRole.user_id == SysUser.user_id)
                .outerjoin(
                    SysRole,
                    (SysRole.role_id == SysUserRole.role_id)
                    & (SysRole.status == '0')
                    & (SysRole.del_flag == '0'),
                )
                .outerjoin(SysRoleMenu, SysRoleMenu.role_id == SysRole.role_id)
                .outerjoin(SysMenu, SysMenu.menu_id == SysRoleMenu.menu_id)
                .where(
                    SysUser.status == '0',
                    SysUser.del_flag == '0',
                    or_(*conditions),
                )
                .distinct()
            )
        ).scalars().all()
        return [int(user_id) for user_id in rows if user_id is not None]

    @classmethod
    async def _resolve_by_partner(
        cls,
        db: AsyncSession,
        *,
        partner_ids: set[int],
        role_keys: set[str],
    ) -> Sequence[int]:
        if not partner_ids:
            return []
        stmt = (
            select(SysUser.user_id)
            .select_from(SysUser)
            .outerjoin(SysUserRole, SysUserRole.user_id == SysUser.user_id)
            .outerjoin(
                SysRole,
                (SysRole.role_id == SysUserRole.role_id)
                & (SysRole.status == '0')
                & (SysRole.del_flag == '0'),
            )
            .where(
                SysUser.status == '0',
                SysUser.del_flag == '0',
                SysUser.partner_id.in_(partner_ids),
            )
        )
        if role_keys:
            stmt = stmt.where(SysRole.role_key.in_(role_keys))
        rows = (await db.execute(stmt.distinct())).scalars().all()
        return [int(user_id) for user_id in rows if user_id is not None]

    @classmethod
    async def _resolve_entrust_supplier_linked_user_ids(
        cls,
        db: AsyncSession,
        supplier_id: int | str | None,
    ) -> Sequence[int]:
        supplier_ids = set(cls.normalize_user_ids([supplier_id]))
        if not supplier_ids:
            return []
        from module_entrust.entity.do.entrust_do import EntrustSupplier

        rows = (
            await db.execute(
                select(SysUser.user_id)
                .select_from(EntrustSupplier)
                .join(SysUser, SysUser.user_id == EntrustSupplier.user_id)
                .where(
                    EntrustSupplier.id.in_(supplier_ids),
                    EntrustSupplier.user_id.is_not(None),
                    SysUser.status == '0',
                    SysUser.del_flag == '0',
                )
                .distinct()
            )
        ).scalars().all()
        return [int(user_id) for user_id in rows if user_id is not None]

    @classmethod
    def _normalize_text_set(cls, values: Iterable[str | None] | None) -> set[str]:
        return {item for value in values or [] if (item := str(value or '').strip())}
