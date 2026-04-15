from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.vo.mold_vo import DeleteMoldModel, MoldAmountModel, MoldModel, MoldPageQueryModel
from module_admin.service.part_service import PartService


class MoldService:
    @classmethod
    async def get_mold_list_services(
        cls, db: AsyncSession, query_object: MoldPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MoldModel]:
        result = await MoldDao.get_mold_list(db, query_object, is_page)
        return await cls._decorate_mold_collection_runtime_status(db, result)

    @classmethod
    async def add_mold_services(cls, db: AsyncSession, mold: MoldModel) -> None:
        if mold.status is None:
            mold.status = 'designing'
        await cls.sync_relation_fields(db, mold)
        await MoldDao.add_mold_dao(db, mold)
        await db.commit()

    @classmethod
    async def edit_mold_services(cls, db: AsyncSession, mold: MoldModel) -> None:
        old_mold = await MoldDao.get_mold_by_id(db, mold.id)
        
        if old_mold:
            if mold.project_id is not None and mold.project_id != old_mold.project_id:
                await cls.sync_relation_fields(db, mold)
            elif mold.project_id is None:
                mold.project_no = None
            else:
                mold.project_id = old_mold.project_id
                mold.project_no = old_mold.project_no
        else:
            await cls.sync_relation_fields(db, mold)
        
        mold_dict = mold.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MoldDao.edit_mold_dao(db, mold_dict)
        await db.commit()

    @classmethod
    async def delete_mold_services(cls, db: AsyncSession, delete_mold: DeleteMoldModel) -> None:
        mold_id_list = delete_mold.ids.split(',') if delete_mold.ids else []
        if mold_id_list:
            mold_ids = [int(mold_id) for mold_id in mold_id_list]
            await PartDao.delete_parts_by_mold_ids_hard(db, mold_ids)
            await MoldDao.delete_mold_amounts_by_relation_ids(db, mold_ids=mold_ids)
            await MoldDao.delete_mold_dao(db, mold_ids)
            await db.commit()

    @classmethod
    async def get_mold_detail_services(cls, db: AsyncSession, mold_id: int) -> Mold | None:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            return None
        return await cls._decorate_single_mold_runtime_status(db, mold)

    @classmethod
    async def get_mold_amount_services(cls, db: AsyncSession, mold_id: int) -> MoldAmountModel | None:
        amount = await MoldDao.get_mold_amount(db, mold_id)
        return MoldAmountModel.model_validate(amount) if amount else None

    @classmethod
    async def get_mold_amount_list_by_mold_id_services(cls, db: AsyncSession, mold_id: int) -> list[MoldAmountModel]:
        amount_list = await MoldDao.get_mold_amount_list_by_mold_id(db, mold_id)
        return [MoldAmountModel.model_validate(item) for item in amount_list]

    @classmethod
    async def get_mold_amount_list_services(cls, db: AsyncSession, project_id: int) -> list[MoldAmountModel]:
        amount_list = await MoldDao.get_mold_amount_list(db, project_id)
        return [MoldAmountModel.model_validate(item) for item in amount_list]

    @classmethod
    async def add_mold_amount_services(cls, db: AsyncSession, amount: MoldAmountModel) -> None:
        await MoldDao.add_mold_amount_dao(db, amount)
        await db.commit()

    @classmethod
    async def edit_mold_amount_services(cls, db: AsyncSession, amount: MoldAmountModel) -> None:
        amount_dict = amount.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MoldDao.edit_mold_amount_dao(db, amount_dict)
        await db.commit()

    @classmethod
    async def delete_mold_amount_services(cls, db: AsyncSession, amount_id: int) -> None:
        await MoldDao.delete_mold_amount_dao(db, amount_id)
        await db.commit()

    @classmethod
    async def sync_relation_fields(cls, db: AsyncSession, mold: MoldModel) -> None:
        if mold.project_id is None:
            mold.project_no = None
            return

        project = await ProjectDao.get_project_by_id(db, mold.project_id)
        if not project:
            raise ServiceException('关联项目不存在')

        mold.project_no = project.project_no

    @classmethod
    async def _decorate_mold_collection_runtime_status(
        cls,
        db: AsyncSession,
        data: PageModel | list[MoldModel] | list[Mold],
    ) -> PageModel | list[MoldModel] | list[dict]:
        if isinstance(data, PageModel):
            data.rows = await cls._decorate_mold_rows_runtime_status(db, data.rows)
            return data
        return await cls._decorate_mold_rows_runtime_status(db, data)

    @classmethod
    async def _decorate_mold_rows_runtime_status(cls, db: AsyncSession, rows: list) -> list:
        mold_rows = rows or []
        mold_ids: list[int] = []
        for mold in mold_rows:
            mold_id = mold.id if hasattr(mold, 'id') else mold.get('id')
            if mold_id is not None:
                mold_ids.append(int(mold_id))

        parts = await PartDao.get_parts_by_mold_ids(db, mold_ids)
        part_status_map: dict[int, list[str]] = defaultdict(list)
        for part in parts:
            if part.mold_id is None:
                continue
            runtime_status = await PartService.resolve_runtime_part_status(db, part)
            part_status_map[int(part.mold_id)].append(runtime_status)

        decorated_rows: list = []
        for row in mold_rows:
            mold_id = row.id if hasattr(row, 'id') else row.get('id')
            mold_part_statuses = part_status_map.get(int(mold_id), []) if mold_id is not None else []
            runtime_status = cls._resolve_runtime_mold_status(row, mold_part_statuses)
            if isinstance(row, dict):
                decorated_rows.append({**row, 'status': runtime_status})
                continue
            if isinstance(row, MoldModel):
                decorated_rows.append(row.model_copy(update={'status': runtime_status}))
                continue
            row_dict = {**getattr(row, '__dict__', {})}
            row_dict.pop('_sa_instance_state', None)
            row_dict['status'] = runtime_status
            decorated_rows.append(row_dict)
        return decorated_rows

    @classmethod
    async def _decorate_single_mold_runtime_status(cls, db: AsyncSession, mold: Mold | dict | MoldModel) -> dict | MoldModel:
        mold_id = mold.id if hasattr(mold, 'id') else mold.get('id')
        parts = await PartDao.get_part_list_by_mold_id(db, int(mold_id)) if mold_id is not None else []
        part_statuses = [await PartService.resolve_runtime_part_status(db, item) for item in parts]
        runtime_status = cls._resolve_runtime_mold_status(mold, part_statuses)
        if isinstance(mold, dict):
            return {**mold, 'status': runtime_status}
        if isinstance(mold, MoldModel):
            return mold.model_copy(update={'status': runtime_status})
        mold_dict = {**getattr(mold, '__dict__', {})}
        mold_dict.pop('_sa_instance_state', None)
        mold_dict['status'] = runtime_status
        return mold_dict

    @classmethod
    def _resolve_runtime_mold_status(cls, mold: Mold | dict | MoldModel, part_statuses: list[str]) -> str:
        if isinstance(mold, dict):
            raw_status = str(mold.get('status') or '').strip()
        else:
            raw_status = str(getattr(mold, 'status', '') or '').strip()
        if raw_status in {'completed', 'assembling'}:
            return raw_status
        if any(status == 'missing_program' for status in part_statuses):
            return 'missing_program'
        return raw_status or 'designing'
