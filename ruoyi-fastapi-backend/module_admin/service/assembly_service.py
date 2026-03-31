from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.assembly_dao import AssemblyDao
from module_admin.entity.do.assembly_do import Assembly
from module_admin.entity.vo.assembly_vo import (
    AssemblyModel,
    AssemblyPageQueryModel,
    DeleteAssemblyModel,
)


class AssemblyService:
    """
    组装管理模块服务层
    """

    @classmethod
    async def get_assembly_list_services(
        cls, db: AsyncSession, query_object: AssemblyPageQueryModel, is_page: bool = False
    ) -> PageModel | list[AssemblyModel]:
        """
        获取组装列表信息
        """
        assembly_list_result = await AssemblyDao.get_assembly_list(db, query_object, is_page)
        return assembly_list_result

    @classmethod
    async def add_assembly_services(cls, db: AsyncSession, assembly: AssemblyModel) -> None:
        """
        新增组装信息
        """
        await AssemblyDao.add_assembly_dao(db, assembly)
        await db.commit()

    @classmethod
    async def edit_assembly_services(cls, db: AsyncSession, assembly: AssemblyModel) -> None:
        """
        编辑组装信息
        """
        assembly_dict = assembly.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await AssemblyDao.edit_assembly_dao(db, assembly_dict)
        await db.commit()

    @classmethod
    async def delete_assembly_services(cls, db: AsyncSession, delete_assembly: DeleteAssemblyModel) -> None:
        """
        删除组装信息
        """
        assembly_id_list = delete_assembly.ids.split(',') if delete_assembly.ids else []
        if assembly_id_list:
            await AssemblyDao.delete_assembly_dao(db, [int(assembly_id) for assembly_id in assembly_id_list])
            await db.commit()

    @classmethod
    async def get_assembly_detail_services(cls, db: AsyncSession, assembly_id: int) -> Assembly | None:
        """
        获取组装详细信息
        """
        assembly = await AssemblyDao.get_assembly_by_id(db, assembly_id)
        return assembly
