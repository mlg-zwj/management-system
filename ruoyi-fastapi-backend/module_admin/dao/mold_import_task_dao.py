from sqlalchemy import delete, select, update

from module_admin.entity.do.mold_import_task_do import MoldImportTask
from module_admin.entity.vo.mold_import_task_vo import MoldImportTaskModel


class MoldImportTaskDao:
    @classmethod
    async def get_task_by_task_id(cls, db, task_id: str) -> MoldImportTask | None:
        if not task_id:
            return None
        return (
            await db.execute(
                select(MoldImportTask).where(MoldImportTask.task_id == task_id, MoldImportTask.is_deleted == 0)
            )
        ).scalars().first()

    @classmethod
    async def add_task_dao(cls, db, task: MoldImportTaskModel) -> MoldImportTask:
        db_task = MoldImportTask(**task.model_dump(exclude={'id'}, exclude_none=True))
        db.add(db_task)
        await db.flush()
        return db_task

    @classmethod
    async def get_latest_task_by_mold_id(cls, db, mold_id: int) -> MoldImportTask | None:
        if mold_id is None:
            return None
        return (
            await db.execute(
                select(MoldImportTask)
                .where(MoldImportTask.mold_id == mold_id, MoldImportTask.is_deleted == 0)
                .order_by(MoldImportTask.created_at.desc(), MoldImportTask.id.desc())
            )
        ).scalars().first()

    @classmethod
    async def get_incomplete_tasks(cls, db) -> list[MoldImportTask]:
        result = await db.execute(
            select(MoldImportTask).where(
                MoldImportTask.is_deleted == 0,
                MoldImportTask.finished_at.is_(None),
                MoldImportTask.status.in_(['part_enriching', 'requirement_syncing']),
            )
        )
        return list(result.scalars().all())

    @classmethod
    async def edit_task_by_task_id(cls, db, task_id: str, payload: dict) -> None:
        await db.execute(update(MoldImportTask).where(MoldImportTask.task_id == task_id).values(**payload))

    @classmethod
    async def delete_tasks_by_mold_ids(cls, db, mold_ids: list[int]) -> None:
        normalized_mold_ids = sorted({int(mold_id) for mold_id in mold_ids if mold_id is not None})
        if not normalized_mold_ids:
            return
        await db.execute(delete(MoldImportTask).where(MoldImportTask.mold_id.in_(normalized_mold_ids)))
