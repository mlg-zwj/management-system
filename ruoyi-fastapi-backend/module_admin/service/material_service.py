from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_dao import MaterialDao
from module_admin.entity.do.material_do import Material
from module_admin.entity.vo.material_supplier_vo import MaterialSupplierModel
from module_admin.entity.vo.material_vo import MaterialModel, MaterialPageQueryModel, DeleteMaterialModel
from module_admin.service.material_supplier_service import MaterialSupplierService


class MaterialService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: MaterialPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await MaterialDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, material_id: int) -> Material | None:
        result = await MaterialDao.get_by_id(db, material_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: MaterialModel) -> Material:
        result = await MaterialDao.add(db, model)
        if result.id is not None and model.supplier_id is not None:
            await MaterialSupplierService.add_services(
                db,
                MaterialSupplierModel(
                    material_id=int(result.id),
                    supplier_id=int(model.supplier_id),
                    is_default=1,
                    priority=1,
                    unit_price=model.unit_price,
                    status='active',
                    created_by=model.created_by,
                ),
            )
            return result
        await db.commit()
        return result

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: MaterialModel) -> None:
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'created_by'})
        await MaterialDao.edit(db, data)
        if model.id is not None and model.supplier_id is not None:
            relations = await MaterialSupplierService.get_options_by_material_services(db, int(model.id))
            exists = next((item for item in relations if item.supplier_id == model.supplier_id), None)
            if exists and exists.id is not None:
                await MaterialSupplierService.edit_services(
                    db,
                    MaterialSupplierModel(
                        id=exists.id,
                        material_id=int(model.id),
                        supplier_id=int(model.supplier_id),
                        is_default=1,
                        priority=exists.priority or 1,
                        unit_price=exists.unit_price,
                        lead_days=exists.lead_days,
                        min_order_qty=exists.min_order_qty,
                        status=exists.status or 'active',
                        remark=exists.remark,
                    ),
                )
                return
            await MaterialSupplierService.add_services(
                db,
                MaterialSupplierModel(
                    material_id=int(model.id),
                    supplier_id=int(model.supplier_id),
                    is_default=1,
                    priority=1,
                    unit_price=model.unit_price,
                    status='active',
                ),
            )
            return
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteMaterialModel) -> None:
        id_list = delete_model.ids.split(',') if delete_model.ids else []
        if id_list:
            await MaterialDao.delete(db, [int(i) for i in id_list])
            await db.commit()
