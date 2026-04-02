from datetime import datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.notice_dao import NoticeDao
from module_admin.entity.do.workflow_do import TodoTask
from module_admin.entity.vo.notice_vo import NoticeModel


class MessageCenterService:
    @classmethod
    async def create_notice(
        cls,
        db: AsyncSession,
        *,
        title: str,
        content: str,
        create_by: str = 'system',
        remark: str | None = None,
    ) -> None:
        notice = NoticeModel(
            notice_title=title[:50],
            notice_type='1',
            notice_content=content.encode('utf-8'),
            status='0',
            create_by=create_by,
            create_time=datetime.now(),
            update_by=create_by,
            update_time=datetime.now(),
            remark=remark,
        )
        await NoticeDao.add_notice_dao(db, notice)

    @classmethod
    async def upsert_todo_task(
        cls,
        db: AsyncSession,
        *,
        business_type: str,
        business_id: int,
        business_no: str | None,
        title: str,
        assignee_id: int,
        assignee_name: str,
        node_name: str,
        due_time: datetime | None = None,
    ) -> None:
        existed = (
            await db.execute(
                select(TodoTask).where(
                    and_(
                        TodoTask.business_type == business_type,
                        TodoTask.business_id == business_id,
                        TodoTask.assignee_id == assignee_id,
                        TodoTask.node_name == node_name,
                        TodoTask.is_deleted == 0,
                    )
                )
            )
        ).scalars().first()

        if existed:
            existed.title = title
            existed.business_no = business_no
            existed.assignee_name = assignee_name
            existed.status = 'pending'
            existed.due_time = due_time
            existed.updated_at = datetime.now()
            return

        db.add(
            TodoTask(
                instance_id=0,
                node_id=0,
                node_name=node_name,
                business_type=business_type,
                business_id=business_id,
                business_no=business_no,
                title=title,
                assignee_id=assignee_id,
                assignee_name=assignee_name,
                status='pending',
                due_time=due_time,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                is_deleted=0,
            )
        )
        await db.flush()

    @classmethod
    async def finish_todo_tasks(
        cls,
        db: AsyncSession,
        *,
        business_type: str,
        business_id: int,
        assignee_id: int | None = None,
    ) -> None:
        stmt = select(TodoTask).where(
            and_(
                TodoTask.business_type == business_type,
                TodoTask.business_id == business_id,
                TodoTask.status == 'pending',
                TodoTask.is_deleted == 0,
            )
        )
        if assignee_id is not None:
            stmt = stmt.where(TodoTask.assignee_id == assignee_id)
        tasks = (await db.execute(stmt)).scalars().all()
        for task in tasks:
            task.status = 'done'
            task.updated_at = datetime.now()
