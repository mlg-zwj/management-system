from sqlalchemy.ext.asyncio import AsyncSession
from common.vo import PageModel
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.entity.do.bom_do import Bom
from module_admin.entity.vo.bom_vo import (
    BomModel,
    BomPageQueryModel,
    DeleteBomModel,
)

class BomService:
    """
    物料清单管理模块服务层
    """

    @staticmethod
    def _fill_material_fields_from_master(bom: dict, material) -> None:
        if not material:
            return
        material_name = bom.get('materialName') or bom.get('material_name')
        specification = bom.get('specification')
        unit = bom.get('unit')
        if not material_name or not str(material_name).strip():
            bom['materialName'] = material.material_name
            bom['material_name'] = material.material_name
        if not specification or not str(specification).strip():
            bom['specification'] = material.specification
        if not unit or not str(unit).strip():
            bom['unit'] = material.unit

    @classmethod
    async def get_bom_list_services(
        cls, db: AsyncSession, query_object: BomPageQueryModel, is_page: bool = False
    ) -> PageModel | list[BomModel]:
        """
        获取物料清单列表信息
        """
        bom_list_result = await BomDao.get_bom_list(db, query_object, is_page)
        
        # 获取每个BOM对应的物料的最新库存数量
        if isinstance(bom_list_result, list):
            for bom in bom_list_result:
                # 检查material_id或materialId字段
                material_id = bom.get('material_id') or bom.get('materialId')
                if material_id:
                    material = await MaterialDao.get_by_id(db, material_id)
                    if material:
                        cls._fill_material_fields_from_master(bom, material)
                        # 同时设置下划线和驼峰命名的字段
                        bom['stock_quantity'] = material.stock_quantity
                        bom['stockQuantity'] = material.stock_quantity
                        # 重新计算缺料数量
                        try:
                            quantity = float(bom.get('quantity', 0) or 0)
                            stock_quantity = float(bom.get('stock_quantity', 0) or 0)
                            bom['shortage_quantity'] = max(0, quantity - stock_quantity)
                            bom['shortageQuantity'] = bom['shortage_quantity']
                        except (ValueError, TypeError):
                            bom['shortage_quantity'] = 0
                            bom['shortageQuantity'] = 0
        elif hasattr(bom_list_result, 'rows'):
            for bom in bom_list_result.rows:
                # 检查material_id或materialId字段
                material_id = bom.get('material_id') or bom.get('materialId')
                if material_id:
                    material = await MaterialDao.get_by_id(db, material_id)
                    if material:
                        cls._fill_material_fields_from_master(bom, material)
                        # 同时设置下划线和驼峰命名的字段
                        bom['stock_quantity'] = material.stock_quantity
                        bom['stockQuantity'] = material.stock_quantity
                        # 重新计算缺料数量
                        try:
                            quantity = float(bom.get('quantity', 0) or 0)
                            stock_quantity = float(bom.get('stock_quantity', 0) or 0)
                            bom['shortage_quantity'] = max(0, quantity - stock_quantity)
                            bom['shortageQuantity'] = bom['shortage_quantity']
                        except (ValueError, TypeError):
                            bom['shortage_quantity'] = 0
                            bom['shortageQuantity'] = 0
        
        return bom_list_result

    @classmethod
    async def add_bom_services(cls, db: AsyncSession, bom: BomModel) -> None:
        """
        新增物料清单信息
        """
        # 根据materialId获取物料的库存数量
        if bom.material_id:
            material = await MaterialDao.get_by_id(db, bom.material_id)
            if material:
                bom.stock_quantity = material.stock_quantity
        await BomDao.add_bom_dao(db, bom)
        await db.commit()

    @classmethod
    async def edit_bom_services(cls, db: AsyncSession, bom: BomModel) -> None:
        """
        编辑物料清单信息
        """
        # 根据materialId获取物料的库存数量
        if bom.material_id:
            material = await MaterialDao.get_by_id(db, bom.material_id)
            if material:
                bom.stock_quantity = material.stock_quantity
        bom_dict = bom.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await BomDao.edit_bom_dao(db, bom_dict)
        await db.commit()

    @classmethod
    async def delete_bom_services(cls, db: AsyncSession, delete_bom: DeleteBomModel) -> None:
        """
        删除物料清单信息
        """
        bom_id_list = delete_bom.ids.split(',') if delete_bom.ids else []
        if bom_id_list:
            await BomDao.delete_bom_dao(db, [int(bom_id) for bom_id in bom_id_list])
            await db.commit()

    @classmethod
    async def get_bom_detail_services(cls, db: AsyncSession, bom_id: int) -> Bom | None:
        """
        获取物料清单详细信息
        """
        bom = await BomDao.get_bom_by_id(db, bom_id)
        return bom

    @classmethod
    async def get_bom_shortage_by_mold_services(cls, db: AsyncSession, mold_id: int) -> list[dict]:
        """
        根据模具ID获取BOM缺料信息
        """
        bom_list = await BomDao.get_bom_shortage_by_mold_id(db, mold_id)
        
        # 获取每个BOM对应的物料的最新库存数量
        for bom in bom_list:
            # 检查material_id或materialId字段
            material_id = bom.get('material_id') or bom.get('materialId')
            if material_id:
                material = await MaterialDao.get_by_id(db, material_id)
                if material:
                    cls._fill_material_fields_from_master(bom, material)
                    # 同时设置下划线和驼峰命名的字段
                    bom['stock_quantity'] = material.stock_quantity
                    bom['stockQuantity'] = material.stock_quantity
                    # 重新计算缺料数量
                    try:
                        quantity = float(bom.get('quantity', 0) or 0)
                        stock_quantity = float(bom.get('stock_quantity', 0) or 0)
                        bom['shortage_quantity'] = max(0, quantity - stock_quantity)
                        bom['shortageQuantity'] = bom['shortage_quantity']
                    except (ValueError, TypeError):
                        bom['shortage_quantity'] = 0
                        bom['shortageQuantity'] = 0
        
        return bom_list
