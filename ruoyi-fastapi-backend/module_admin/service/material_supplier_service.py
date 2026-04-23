from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.material_requirement_dao import MaterialRequirementDao
from module_admin.dao.material_supplier_dao import MaterialSupplierDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.material_supplier_do import MaterialSupplier
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.vo.material_supplier_vo import (
    DeleteMaterialSupplierModel,
    MaterialSupplierModel,
    MaterialSupplierPageQueryModel,
)


class MaterialSupplierService:
    @staticmethod
    def _is_default(value: int | None) -> bool:
        return int(value or 0) == 1

    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: MaterialSupplierPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        return await MaterialSupplierDao.get_list(db, query_object, is_page)

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, material_supplier_id: int) -> MaterialSupplier | None:
        return await MaterialSupplierDao.get_by_id(db, material_supplier_id)

    @classmethod
    async def get_options_by_material_services(cls, db: AsyncSession, material_id: int) -> list[MaterialSupplierModel]:
        rows = await MaterialSupplierDao.get_active_by_material_id(db, material_id)
        return [MaterialSupplierModel.model_validate(row) for row in rows]

    @classmethod
    async def get_options_by_requirement_services(cls, db: AsyncSession, requirement_id: int) -> list[MaterialSupplierModel]:
        rows = await MaterialSupplierDao.get_active_by_requirement_id(db, requirement_id)
        return [MaterialSupplierModel.model_validate(row) for row in rows]

    @classmethod
    async def get_partner_options_services(cls, db: AsyncSession) -> list[Partner]:
        rows = await db.execute(
            select(Partner)
            .where(
                Partner.partner_type == 2,
                Partner.status == 'active',
                Partner.is_deleted == 0,
            )
            .order_by(Partner.partner_code.asc(), Partner.id.asc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def _prepare_model(cls, db: AsyncSession, model: MaterialSupplierModel) -> tuple[Material | None, Partner]:
        if model.material_id is None and model.material_requirement_id is None:
            raise ServiceException(message='物料不能为空')
        if model.supplier_id is None:
            raise ServiceException(message='供应商不能为空')

        material = None
        if model.material_requirement_id is not None:
            requirement = await MaterialRequirementDao.get_requirement_by_id(db, int(model.material_requirement_id))
            if not requirement or int(getattr(requirement, 'is_deleted', 0) or 0) == 1:
                raise ServiceException(message='钢料需求不存在')
            model.material_no = getattr(requirement, 'material_no', None)
            model.material_name = getattr(requirement, 'material_name', None)
            model.material_id = None
        else:
            material = await MaterialDao.get_by_id(db, int(model.material_id))
            if not material or int(material.is_deleted or 0) == 1:
                raise ServiceException(message='物料不存在')
            model.material_no = material.material_no
            model.material_name = material.material_name

        supplier = await PartnerDao.get_partner_by_id(db, int(model.supplier_id))
        if not supplier or int(supplier.is_deleted or 0) == 1 or int(supplier.partner_type or 0) != 2:
            raise ServiceException(message='供应商不存在或不是供应商类型')
        if supplier.status != 'active':
            raise ServiceException(message='供应商已停用')

        model.supplier_name = supplier.partner_name
        model.status = model.status or 'active'
        model.priority = model.priority if model.priority is not None else 100
        model.is_default = 1 if cls._is_default(model.is_default) else 0
        return material, supplier

    @classmethod
    async def _sync_material_default(
        cls, db: AsyncSession, material_id: int, supplier_id: int | None, supplier_name: str | None
    ) -> None:
        await MaterialDao.edit(
            db,
            {
                'id': material_id,
                'supplier_id': supplier_id,
                'supplier_name': supplier_name,
                'updated_at': datetime.now(),
            },
        )

    @classmethod
    async def add_services(cls, db: AsyncSession, model: MaterialSupplierModel) -> MaterialSupplier:
        await cls._prepare_model(db, model)
        duplicate = await MaterialSupplierDao.get_duplicate(
            db,
            int(model.supplier_id),
            material_id=int(model.material_id) if model.material_id is not None else None,
            material_requirement_id=int(model.material_requirement_id) if model.material_requirement_id is not None else None,
        )
        if duplicate:
            raise ServiceException(message='当前物料已维护该供应商')

        db_obj = await MaterialSupplierDao.add(db, model)
        if cls._is_default(db_obj.is_default):
            if db_obj.material_requirement_id is not None:
                await MaterialSupplierDao.clear_default_by_requirement_id(db, int(db_obj.material_requirement_id), exclude_id=int(db_obj.id))
            elif db_obj.material_id is not None:
                await MaterialSupplierDao.clear_default_by_material_id(db, int(db_obj.material_id), exclude_id=int(db_obj.id))
                await cls._sync_material_default(db, int(db_obj.material_id), int(db_obj.supplier_id), db_obj.supplier_name)
        await db.commit()
        return db_obj

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: MaterialSupplierModel) -> None:
        if model.id is None:
            raise ServiceException(message='物料供应商关系ID不能为空')
        original = await MaterialSupplierDao.get_by_id(db, int(model.id))
        if not original:
            raise ServiceException(message='物料供应商关系不存在')

        effective = MaterialSupplierModel.model_validate(original)
        patch = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        for key, value in patch.items():
            setattr(effective, key, value)

        await cls._prepare_model(db, effective)
        duplicate = await MaterialSupplierDao.get_duplicate(
            db,
            int(effective.supplier_id),
            material_id=int(effective.material_id) if effective.material_id is not None else None,
            material_requirement_id=int(effective.material_requirement_id) if effective.material_requirement_id is not None else None,
            exclude_id=int(effective.id)
        )
        if duplicate:
            raise ServiceException(message='当前物料已维护该供应商')

        data = effective.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        data['updated_at'] = datetime.now()
        await MaterialSupplierDao.edit(db, data)

        if cls._is_default(effective.is_default):
            if effective.material_requirement_id is not None:
                await MaterialSupplierDao.clear_default_by_requirement_id(db, int(effective.material_requirement_id), exclude_id=int(effective.id))
            elif effective.material_id is not None:
                await MaterialSupplierDao.clear_default_by_material_id(db, int(effective.material_id), exclude_id=int(effective.id))
                await cls._sync_material_default(db, int(effective.material_id), int(effective.supplier_id), effective.supplier_name)
        elif cls._is_default(original.is_default) and effective.material_id is not None and effective.material_requirement_id is None:
            await cls._sync_material_default(db, int(effective.material_id), None, None)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteMaterialSupplierModel) -> None:
        id_list = [int(item) for item in delete_model.ids.split(',') if item] if delete_model.ids else []
        if not id_list:
            return
        rows = [row for row in [await MaterialSupplierDao.get_by_id(db, item) for item in id_list] if row]
        await MaterialSupplierDao.delete(db, id_list)
        for row in rows:
            if cls._is_default(row.is_default) and row.material_id is not None and row.material_requirement_id is None:
                await cls._sync_material_default(db, int(row.material_id), None, None)
        await db.commit()

    @classmethod
    async def resolve_supplier_for_material(
        cls, db: AsyncSession, material_id: int | None, supplier_id: int | None, supplier_name: str | None
    ) -> tuple[int | None, str | None]:
        if supplier_id is not None and supplier_name:
            return supplier_id, supplier_name
        if material_id is None:
            return supplier_id, supplier_name

        relations = await MaterialSupplierDao.get_active_by_material_id(db, int(material_id))
        default_relation = next((item for item in relations if cls._is_default(item.is_default)), None)
        picked = default_relation or (relations[0] if len(relations) == 1 else None)
        if picked:
            return int(picked.supplier_id), picked.supplier_name

        material = await MaterialDao.get_by_id(db, int(material_id))
        if material and material.supplier_id is not None:
            return int(material.supplier_id), supplier_name or material.supplier_name
        return supplier_id, supplier_name
