from typing import Any
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased
from common.vo import PageModel
from module_admin.entity.do.bom_do import Bom
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.bom_vo import BomModel, BomPageQueryModel
from utils.common_util import CamelCaseUtil
from utils.page_util import PageUtil

class BomDao:
    """
    物料清单管理模块数据库操作层
    """

    @classmethod
    async def get_bom_by_id(cls, db: AsyncSession, bom_id: int) -> Bom | None:
        """
        根据BOM id获取BOM详细信息
        """
        bom_info = (await db.execute(select(Bom).where(Bom.id == bom_id))).scalars().first()
        return bom_info

    @classmethod
    async def get_bom_list(
        cls, db: AsyncSession, query_object: BomPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取BOM列表信息（关联查询模具和零件名称）
        """
        query = (
            select(
                Bom.id,
                Bom.bom_no,
                Bom.mold_id,
                Mold.mold_name.label('mold_name'),
                Bom.part_id,
                Part.part_name.label('part_name'),
                Bom.material_id,
                func.coalesce(func.nullif(Bom.material_name, ''), Material.material_name).label('material_name'),
                func.coalesce(func.nullif(Bom.specification, ''), Material.specification).label('specification'),
                Bom.quantity,
                func.coalesce(func.nullif(Bom.unit, ''), Material.unit).label('unit'),
                Bom.stock_quantity,
                Bom.is_purchased,
                Bom.purchase_id,
                Bom.expected_date,
                Bom.remark,
                Bom.created_at,
                Bom.updated_at,
                Bom.is_deleted,
                Bom.created_by,
                Bom.updated_by,
            )
            .outerjoin(Mold, Bom.mold_id == Mold.id)
            .outerjoin(Part, Bom.part_id == Part.id)
            .outerjoin(Material, Bom.material_id == Material.id)
            .where(
                Bom.bom_no.like(f'%{query_object.bom_no}%') if query_object.bom_no else True,
                Bom.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                Bom.part_id == query_object.part_id if query_object.part_id is not None else True,
                Bom.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                Bom.is_deleted == 0,
            )
            .order_by(Bom.id.desc())
            .distinct()
        )
        bom_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        
        # 动态计算缺料数量
        if isinstance(bom_list, PageModel):
            for item in bom_list.rows:
                try:
                    quantity = float(item.get('quantity', 0) or 0)
                    stock_quantity = float(item.get('stock_quantity', 0) or 0)
                    item['stockQuantity'] = stock_quantity  # 添加驼峰命名的库存字段
                    item['shortage_quantity'] = max(0, quantity - stock_quantity)
                    item['shortageQuantity'] = item['shortage_quantity']  # 添加驼峰命名的字段
                except (ValueError, TypeError):
                    item['stockQuantity'] = 0  # 添加驼峰命名的库存字段
                    item['shortage_quantity'] = 0
                    item['shortageQuantity'] = 0
        else:
            for item in bom_list:
                try:
                    quantity = float(item.get('quantity', 0) or 0)
                    stock_quantity = float(item.get('stock_quantity', 0) or 0)
                    item['stockQuantity'] = stock_quantity  # 添加驼峰命名的库存字段
                    item['shortage_quantity'] = max(0, quantity - stock_quantity)
                    item['shortageQuantity'] = item['shortage_quantity']  # 添加驼峰命名的字段
                except (ValueError, TypeError):
                    item['stockQuantity'] = 0  # 添加驼峰命名的库存字段
                    item['shortage_quantity'] = 0
                    item['shortageQuantity'] = 0
        
        return CamelCaseUtil.transform_result(bom_list)

    @classmethod
    async def add_bom_dao(cls, db: AsyncSession, bom: BomModel) -> Bom:
        """
        新增物料清单数据库操作
        """
        db_bom = Bom(**bom.model_dump(exclude={'id', 'created_at', 'updated_at', 'mold_name', 'part_name'}, exclude_none=True))
        db.add(db_bom)
        await db.flush()
        return db_bom

    @classmethod
    async def edit_bom_dao(cls, db: AsyncSession, bom: dict) -> None:
        """
        编辑物料清单数据库操作
        """
        exclude_keys = {'id', 'mold_name', 'part_name'}
        filtered_bom = {k: v for k, v in bom.items() if k not in exclude_keys}
        await db.execute(update(Bom).where(Bom.id == bom.get('id')).values(**filtered_bom))

    @classmethod
    async def delete_bom_dao(cls, db: AsyncSession, bom_ids: list[int]) -> None:
        """
        删除物料清单数据库操作
        """
        await db.execute(delete(Bom).where(Bom.id.in_(bom_ids)))

    @classmethod
    async def get_bom_shortage_by_mold_id(cls, db: AsyncSession, mold_id: int) -> list[dict[str, Any]]:
        """
        根据模具ID获取BOM缺料信息
        """
        query = (
            select(
                Bom.id,
                Bom.bom_no,
                Bom.mold_id,
                Bom.part_id,
                Part.part_name.label('part_name'),
                Bom.material_id,
                func.coalesce(func.nullif(Bom.material_name, ''), Material.material_name).label('material_name'),
                func.coalesce(func.nullif(Bom.specification, ''), Material.specification).label('specification'),
                Bom.quantity,
                func.coalesce(func.nullif(Bom.unit, ''), Material.unit).label('unit'),
                Bom.stock_quantity,
                Bom.is_purchased,
                Bom.purchase_id,
                Bom.expected_date,
                Bom.remark,
            )
            .outerjoin(Part, Bom.part_id == Part.id)
            .outerjoin(Material, Bom.material_id == Material.id)
            .where(
                Bom.mold_id == mold_id,
                Bom.is_deleted == 0,
            )
            .order_by(Bom.id.desc())
        )
        result = await db.execute(query)
        bom_list = [dict(row._mapping) for row in result.fetchall()]
        
        # 动态计算缺料数量
        for item in bom_list:
            try:
                quantity = float(item.get('quantity', 0) or 0)
                stock_quantity = float(item.get('stock_quantity', 0) or 0)
                item['stockQuantity'] = stock_quantity  # 添加驼峰命名的库存字段
                item['shortage_quantity'] = max(0, quantity - stock_quantity)
                item['shortageQuantity'] = item['shortage_quantity']  # 添加驼峰命名的字段
            except (ValueError, TypeError):
                item['stockQuantity'] = 0  # 添加驼峰命名的库存字段
                item['shortage_quantity'] = 0
                item['shortageQuantity'] = 0
        
        return bom_list
