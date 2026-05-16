from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.project_node_dao import ProjectNodeDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.entity.do.project_node_do import ProjectNode
from module_admin.entity.vo.project_node_vo import (
    DeleteProjectNodeModel,
    ProjectNodeModel,
    ProjectNodePageQueryModel,
    ProjectNodeProgressModel,
)


class ProjectNodeService:
    DEFAULT_NODE_DEFINITIONS = [
        {'node_code': 'design', 'node_name': '设计', 'node_type': '设计'},
        {'node_code': 'purchase', 'node_name': '采购', 'node_type': '采购'},
        {'node_code': 'machining', 'node_name': '加工', 'node_type': '加工'},
        {'node_code': 'assembly', 'node_name': '组装', 'node_type': '组装'},
        {'node_code': 'trial', 'node_name': '试模', 'node_type': '试模'},
        {'node_code': 'delivery', 'node_name': '交付', 'node_type': '交付'},
    ]

    @classmethod
    async def get_project_node_list_services(
        cls, db: AsyncSession, query_object: ProjectNodePageQueryModel, is_page: bool = False
    ) -> PageModel | list[ProjectNodeModel]:
        result = await ProjectNodeDao.get_project_node_list(db, query_object, is_page)
        if is_page:
            return PageModel(
                rows=[ProjectNodeModel.model_validate(row) for row in result.rows],
                total=result.total,
            )
        else:
            return [ProjectNodeModel.model_validate(row) for row in result]

    @classmethod
    async def get_project_nodes_by_project_id_services(
        cls, db: AsyncSession, project_id: int
    ) -> list[ProjectNodeModel]:
        created = await cls.ensure_default_project_nodes_services(db, project_id)
        if created:
            await db.commit()
        nodes = await ProjectNodeDao.get_nodes_by_project_id(db, project_id)
        return [ProjectNodeModel.model_validate(node) for node in nodes]

    @classmethod
    async def add_project_node_services(
        cls, db: AsyncSession, project_node: ProjectNodeModel, created_by: int
    ) -> None:
        project_node.created_by = created_by
        await ProjectNodeDao.add_project_node_dao(db, project_node)

    @classmethod
    async def ensure_default_project_nodes_services(
        cls, db: AsyncSession, project_id: int | None, created_by: int | None = None
    ) -> bool:
        if not project_id:
            return False
        existing_nodes = await ProjectNodeDao.get_nodes_by_project_id(db, int(project_id))
        if existing_nodes:
            return False
        nodes = [
            ProjectNodeModel(
                project_id=int(project_id),
                node_code=item['node_code'],
                node_name=item['node_name'],
                node_type=item['node_type'],
                status=0,
                progress=0,
                sort_order=index * 10,
                created_by=created_by,
            )
            for index, item in enumerate(cls.DEFAULT_NODE_DEFINITIONS, start=1)
        ]
        await ProjectNodeDao.batch_add_project_nodes_dao(db, nodes, created_by or 0)
        return True

    @classmethod
    async def batch_add_project_nodes_services(
        cls, db: AsyncSession, nodes: list[ProjectNodeModel], created_by: int
    ) -> None:
        await ProjectNodeDao.batch_add_project_nodes_dao(db, nodes, created_by)

    @classmethod
    async def edit_project_node_services(
        cls, db: AsyncSession, project_node: ProjectNodeModel, updated_by: int
    ) -> None:
        project_node.updated_by = updated_by
        await ProjectNodeDao.edit_project_node_dao(db, project_node.model_dump(exclude_none=True))

    @classmethod
    async def update_project_node_progress_services(
        cls, db: AsyncSession, progress_data: ProjectNodeProgressModel, updated_by: int
    ) -> None:
        await ProjectNodeDao.update_project_node_progress_dao(db, progress_data, updated_by)

    @classmethod
    async def delete_project_node_services(
        cls, db: AsyncSession, delete_project_node: DeleteProjectNodeModel
    ) -> None:
        project_node_ids = [int(x) for x in delete_project_node.ids.split(',')]
        await ProjectNodeDao.delete_project_node_dao(db, project_node_ids)

    @classmethod
    async def get_project_node_detail_services(
        cls, db: AsyncSession, project_node_id: int
    ) -> ProjectNode | None:
        return await ProjectNodeDao.get_project_node_by_id(db, project_node_id)

    @classmethod
    async def get_project_progress_services(cls, db: AsyncSession, project_id: int) -> dict:
        nodes = await ProjectNodeDao.get_nodes_by_project_id(db, project_id)
        molds = await MoldDao.get_molds_by_project_id(db, project_id)
        
        total_nodes = len(nodes)
        completed_nodes = sum(1 for node in nodes if node.status == 2)
        total_progress = sum(node.progress or 0 for node in nodes)
        
        total_molds = len(molds)
        completed_molds = sum(1 for mold in molds if mold.status == 'completed')
        
        total_items = total_nodes + total_molds
        completed_items = completed_nodes + completed_molds
        
        if total_items > 0:
            node_weight = total_nodes / total_items
            mold_weight = total_molds / total_items
            
            node_progress = total_progress // total_nodes if total_nodes > 0 else 0
            mold_progress = 100 if total_molds > 0 and completed_molds == total_molds else (completed_molds / total_molds * 100 if total_molds > 0 else 0)
            
            avg_progress = int(node_progress * node_weight + mold_progress * mold_weight)
        else:
            avg_progress = 0
        
        return {
            'total_nodes': total_nodes,
            'completed_nodes': completed_nodes,
            'total_molds': total_molds,
            'completed_molds': completed_molds,
            'progress': avg_progress,
            'nodes': [ProjectNodeModel.model_validate(node) for node in nodes],
        }
