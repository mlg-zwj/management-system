from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.part_nc_requirement_dao import PartNcRequirementDao
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.part_nc_requirement_vo import DeletePartNcRequirementModel, PartNcRequirementModel


class PartNcRequirementService:
    @classmethod
    async def get_list_by_part_id_services(cls, db: AsyncSession, part_id: int) -> list[PartNcRequirementModel]:
        rows = await PartNcRequirementDao.get_list_by_part_id(db, part_id)
        return [PartNcRequirementModel.model_validate(item) for item in rows]

    @classmethod
    async def add_services(cls, db: AsyncSession, requirement: PartNcRequirementModel) -> None:
        await PartNcRequirementDao.add_dao(db, requirement)
        await db.commit()

    @classmethod
    async def edit_services(cls, db: AsyncSession, requirement: PartNcRequirementModel) -> None:
        payload = requirement.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PartNcRequirementDao.edit_dao(db, payload)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeletePartNcRequirementModel) -> None:
        requirement_id_list = delete_model.ids.split(',') if delete_model.ids else []
        if requirement_id_list:
            await PartNcRequirementDao.delete_dao(db, [int(item) for item in requirement_id_list])
            await db.commit()

    @classmethod
    async def get_summary_map_services(cls, db: AsyncSession, part_ids: list[int]) -> dict[int, dict]:
        return await PartNcRequirementDao.build_summary_map(db, part_ids)
