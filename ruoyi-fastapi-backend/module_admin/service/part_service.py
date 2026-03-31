from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.part_vo import DeletePartModel, PartModel, PartPageQueryModel


class PartService:
    """
    零件管理模块服务层
    """

    @classmethod
    async def get_part_list_services(
        cls, db: AsyncSession, query_object: PartPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartModel]:
        """
        获取零件列表信息
        """
        return await PartDao.get_part_list(db, query_object, is_page)

    @classmethod
    async def add_part_services(cls, db: AsyncSession, part: PartModel) -> None:
        """
        新增零件信息
        """
        await cls.sync_relation_fields(db, part)
        await PartDao.add_part_dao(db, part)
        await db.commit()

    @classmethod
    async def edit_part_services(cls, db: AsyncSession, part: PartModel) -> None:
        """
        编辑零件信息
        """
        await cls.sync_relation_fields(db, part)
        part_dict = part.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PartDao.edit_part_dao(db, part_dict)
        await db.commit()

    @classmethod
    async def delete_part_services(cls, db: AsyncSession, delete_part: DeletePartModel) -> None:
        """
        删除零件信息
        """
        part_id_list = delete_part.ids.split(',') if delete_part.ids else []
        if part_id_list:
            await PartDao.delete_part_dao(db, [int(part_id) for part_id in part_id_list])
            await db.commit()

    @classmethod
    async def get_part_detail_services(cls, db: AsyncSession, part_id: int) -> Part | None:
        """
        获取零件详细信息
        """
        return await PartDao.get_part_by_id(db, part_id)

    @classmethod
    async def sync_relation_fields(cls, db: AsyncSession, part: PartModel) -> None:
        """
        根据关联模具同步冗余编号字段
        """
        if part.mold_id is None:
            part.mold_no = None
            return

        mold = await MoldDao.get_mold_by_id(db, part.mold_id)
        if not mold:
            raise ServiceException('关联模具不存在')

        part.mold_no = mold.mold_no
