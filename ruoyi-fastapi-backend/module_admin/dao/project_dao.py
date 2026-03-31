from typing import Any

from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.project_do import Project
from module_admin.entity.vo.project_vo import ProjectModel, ProjectPageQueryModel
from utils.page_util import PageUtil


class ProjectDao:
    """
    项目管理模块数据库操作层
    """

    @classmethod
    async def get_project_by_id(cls, db: AsyncSession, project_id: int) -> Project | None:
        """
        根据项目id获取项目详细信息
        """
        project_info = (await db.execute(select(Project).where(Project.id == project_id))).scalars().first()
        return project_info

    @classmethod
    async def get_project_list_by_ids(cls, db: AsyncSession, project_ids: list[int]) -> list[Project]:
        """
        根据项目ID列表获取项目信息
        """
        if not project_ids:
            return []
        project_list = (await db.execute(select(Project).where(Project.id.in_(project_ids)))).scalars().all()
        return list(project_list)

    @classmethod
    async def get_project_list(
        cls, db: AsyncSession, query_object: ProjectPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取项目列表信息
        """
        project_ids = []
        ids_value = getattr(query_object, 'ids', None)
        if ids_value:
            project_ids = [int(project_id) for project_id in str(ids_value).split(',') if str(project_id).strip()]

        query = (
            select(Project)
            .where(
                Project.id.in_(project_ids) if project_ids else True,
                Project.project_no.like(f'%{query_object.project_no}%') if query_object.project_no else True,
                Project.project_name.like(f'%{query_object.project_name}%') if query_object.project_name else True,
                Project.contract_no.like(f'%{query_object.contract_no}%') if query_object.contract_no else True,
                Project.project_type == query_object.project_type if query_object.project_type is not None else True,
                Project.status == query_object.status if query_object.status is not None else True,
                Project.is_outsourcing == query_object.is_outsourcing if query_object.is_outsourcing is not None else True,
                Project.outsource_type == query_object.outsource_type if query_object.outsource_type else True,
            )
            .order_by(Project.id.desc())
            .distinct()
        )
        project_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return project_list

    @classmethod
    async def get_project_by_project_no(cls, db: AsyncSession, project_no: str) -> Project | None:
        """
        根据项目编号获取项目
        """
        project_info = (
            await db.execute(select(Project).where(Project.project_no == project_no).order_by(Project.id.desc()))
        ).scalars().first()
        return project_info

    @classmethod
    async def get_projects_by_contracts(
        cls,
        db: AsyncSession,
        contract_ids: list[int] | None = None,
        contract_nos: list[str] | None = None,
    ) -> list[Project]:
        conditions = []
        if contract_ids:
            conditions.append(Project.contract_id.in_(contract_ids))
        if contract_nos:
            conditions.append(Project.contract_no.in_(contract_nos))
        if not conditions:
            return []
        query = select(Project).where(or_(*conditions)).order_by(Project.id.desc())
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def add_project_dao(cls, db: AsyncSession, project: ProjectModel) -> Project:
        """
        新增项目数据库操作
        """
        db_project = Project(**project.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_project)
        await db.flush()
        return db_project

    @classmethod
    async def edit_project_dao(cls, db: AsyncSession, project: dict) -> None:
        """
        编辑项目数据库操作
        """
        await db.execute(update(Project).where(Project.id == project.get('id')).values(**project))

    @classmethod
    async def delete_project_dao(cls, db: AsyncSession, project_ids: list[int]) -> None:
        """
        删除项目数据库操作
        """
        await db.execute(delete(Project).where(Project.id.in_(project_ids)))
