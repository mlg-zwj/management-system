from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.project_node_do import ProjectNode
from module_admin.entity.vo.project_node_vo import (
    ProjectNodeModel,
    ProjectNodePageQueryModel,
    ProjectNodeProgressModel,
)
from utils.page_util import PageUtil


class ProjectNodeDao:
    @classmethod
    async def get_project_node_by_id(cls, db: AsyncSession, project_node_id: int) -> ProjectNode | None:
        result = await db.execute(
            select(ProjectNode).where(ProjectNode.id == project_node_id, ProjectNode.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_project_node_list(
        cls, db: AsyncSession, query_object: ProjectNodePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        conditions = [ProjectNode.is_deleted == 0]
        if query_object.project_id is not None:
            conditions.append(ProjectNode.project_id == query_object.project_id)
        if query_object.node_name:
            conditions.append(ProjectNode.node_name.like(f'%{query_object.node_name}%'))
        if query_object.node_type:
            conditions.append(ProjectNode.node_type == query_object.node_type)
        if query_object.status is not None:
            conditions.append(ProjectNode.status == query_object.status)
        if query_object.department_id is not None:
            conditions.append(ProjectNode.department_id == query_object.department_id)
        if query_object.assignee_id is not None:
            conditions.append(ProjectNode.assignee_id == query_object.assignee_id)
        query = (
            select(ProjectNode)
            .where(*conditions)
            .order_by(ProjectNode.sort_order.asc(), ProjectNode.id.asc())
        )
        if is_page:
            count_query = select(func.count()).select_from(ProjectNode).where(*conditions)
            total = (await db.execute(count_query)).scalar()
            page_result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size)
            return PageModel(rows=page_result, total=total)
        else:
            result = await db.execute(query)
            return [row.__dict__ for row in result.scalars().all()]

    @classmethod
    async def get_nodes_by_project_id(cls, db: AsyncSession, project_id: int) -> list[ProjectNode]:
        result = await db.execute(
            select(ProjectNode)
            .where(ProjectNode.project_id == project_id, ProjectNode.is_deleted == 0)
            .order_by(ProjectNode.sort_order.asc(), ProjectNode.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def add_project_node_dao(cls, db: AsyncSession, project_node: ProjectNodeModel) -> ProjectNode:
        db_project_node = ProjectNode(**project_node.model_dump(exclude={'id', 'created_at', 'updated_at'}))
        db.add(db_project_node)
        await db.flush()
        return db_project_node

    @classmethod
    async def edit_project_node_dao(cls, db: AsyncSession, project_node: dict) -> None:
        await db.execute(
            update(ProjectNode).where(ProjectNode.id == project_node.get('id')).values(**project_node)
        )

    @classmethod
    async def update_project_node_progress_dao(
        cls, db: AsyncSession, progress_data: ProjectNodeProgressModel, updated_by: int
    ) -> None:
        update_data = {'updated_by': updated_by}
        if progress_data.status is not None:
            update_data['status'] = progress_data.status
        if progress_data.progress is not None:
            update_data['progress'] = progress_data.progress
        if progress_data.actual_start_date is not None:
            update_data['actual_start_date'] = progress_data.actual_start_date
        if progress_data.actual_end_date is not None:
            update_data['actual_end_date'] = progress_data.actual_end_date
        if progress_data.remark is not None:
            update_data['remark'] = progress_data.remark
        await db.execute(
            update(ProjectNode).where(ProjectNode.id == progress_data.id).values(**update_data)
        )

    @classmethod
    async def delete_project_node_dao(cls, db: AsyncSession, project_node_ids: list[int]) -> None:
        await db.execute(
            update(ProjectNode).where(ProjectNode.id.in_(project_node_ids)).values(is_deleted=1)
        )

    @classmethod
    async def batch_add_project_nodes_dao(
        cls, db: AsyncSession, nodes: list[ProjectNodeModel], created_by: int
    ) -> None:
        db_nodes = []
        for node in nodes:
            node_data = node.model_dump(exclude={'id', 'created_at', 'updated_at', 'created_by', 'updated_by'})
            node_data['created_by'] = created_by
            db_nodes.append(ProjectNode(**node_data))
        db.add_all(db_nodes)
