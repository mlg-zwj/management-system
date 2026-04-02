from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.project_dao import ProjectDao


class ProductionLifecycleService:
    @classmethod
    async def mark_project_in_progress_by_mold_id(cls, db: AsyncSession, mold_id: int | None) -> None:
        if not mold_id:
            return
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold or not mold.project_id:
            return
        project = await ProjectDao.get_project_by_id(db, int(mold.project_id))
        if not project:
            return
        if int(project.status or 0) != 5:
            await ProjectDao.edit_project_dao(
                db,
                {
                    'id': int(project.id),
                    'status': 2,
                    'actual_end_date': None,
                },
            )

    @classmethod
    async def handle_assembly_started(cls, db: AsyncSession, mold_id: int | None) -> None:
        if not mold_id:
            return
        await MoldDao.edit_mold_dao(
            db,
            {
                'id': int(mold_id),
                'status': 'assembling',
                'assembly_status': 1,
                'is_complete': 0,
            },
        )
        await cls.mark_project_in_progress_by_mold_id(db, mold_id)

    @classmethod
    async def handle_assembly_completed(cls, db: AsyncSession, mold_id: int | None) -> None:
        if not mold_id:
            return
        await MoldDao.edit_mold_dao(
            db,
            {
                'id': int(mold_id),
                'status': 'assembling',
                'assembly_status': 2,
                'is_complete': 0,
            },
        )
        await cls.mark_project_in_progress_by_mold_id(db, mold_id)

    @classmethod
    async def handle_assembly_interrupted(cls, db: AsyncSession, mold_id: int | None) -> None:
        if not mold_id:
            return
        await MoldDao.edit_mold_dao(
            db,
            {
                'id': int(mold_id),
                'status': 'machining',
                'assembly_status': 3,
                'is_complete': 0,
            },
        )
        await cls.mark_project_in_progress_by_mold_id(db, mold_id)

    @classmethod
    async def handle_trial_started(cls, db: AsyncSession, mold_id: int | None) -> None:
        if not mold_id:
            return
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            return
        await MoldDao.edit_mold_dao(
            db,
            {
                'id': int(mold_id),
                'status': 'assembling',
                'trial_status': 1,
                'trial_count': int(mold.trial_count or 0) + 1,
                'trial_date': datetime.now(),
                'is_complete': 0,
            },
        )
        await cls.mark_project_in_progress_by_mold_id(db, mold_id)

    @classmethod
    async def handle_trial_completed(
        cls, db: AsyncSession, mold_id: int | None, *, passed: bool, trial_result: str | None = None
    ) -> None:
        if not mold_id:
            return
        update_data = {
            'id': int(mold_id),
            'trial_date': datetime.now(),
            'trial_result': trial_result,
            'is_complete': 0,
        }
        if passed:
            update_data.update({'status': 'assembling', 'trial_status': 2, 'assembly_status': 2})
        else:
            update_data.update({'status': 'machining', 'trial_status': 3, 'assembly_status': 3})
        await MoldDao.edit_mold_dao(db, update_data)
        await cls.mark_project_in_progress_by_mold_id(db, mold_id)

    @classmethod
    async def handle_delivery_delivered(cls, db: AsyncSession, mold_id: int | None) -> None:
        await cls.mark_project_in_progress_by_mold_id(db, mold_id)

    @classmethod
    async def handle_delivery_received(cls, db: AsyncSession, mold_id: int | None, *, accepted: bool) -> None:
        if not mold_id:
            return
        if accepted:
            await MoldDao.edit_mold_dao(
                db,
                {
                    'id': int(mold_id),
                    'status': 'completed',
                    'is_complete': 1,
                    'actual_end_time': datetime.now(),
                },
            )
            await cls.sync_project_completion_by_mold_id(db, mold_id)
        else:
            await MoldDao.edit_mold_dao(
                db,
                {
                    'id': int(mold_id),
                    'status': 'assembling',
                    'assembly_status': 3,
                    'is_complete': 0,
                    'actual_end_time': None,
                },
            )
            await cls.mark_project_in_progress_by_mold_id(db, mold_id)

    @classmethod
    async def sync_project_completion_by_mold_id(cls, db: AsyncSession, mold_id: int | None) -> None:
        if not mold_id:
            return
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold or not mold.project_id:
            return
        molds = await MoldDao.get_molds_by_project_id(db, int(mold.project_id))
        if not molds:
            return
        all_completed = all((item.status == 'completed' or int(item.is_complete or 0) == 1) for item in molds)
        payload = {'id': int(mold.project_id)}
        if all_completed:
            payload.update({'status': 5, 'actual_end_date': datetime.now()})
        else:
            payload.update({'status': 2, 'actual_end_date': None})
        await ProjectDao.edit_project_dao(db, payload)
