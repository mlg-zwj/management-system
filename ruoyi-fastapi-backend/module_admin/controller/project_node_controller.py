from datetime import datetime
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.project_node_vo import (
    DeleteProjectNodeModel,
    ProjectNodeModel,
    ProjectNodePageQueryModel,
    ProjectNodeProgressModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.project_node_service import ProjectNodeService
from utils.log_util import logger
from utils.response_util import ResponseUtil

project_node_controller = APIRouterPro(
    prefix='/system/projectNode',
    order_num=11,
    tags=['系统管理-项目流程节点'],
    dependencies=[PreAuthDependency()],
)


@project_node_controller.get(
    '/list',
    summary='获取项目流程节点分页列表接口',
    description='用于获取项目流程节点分页列表',
    response_model=PageResponseModel[ProjectNodeModel],
    dependencies=[UserInterfaceAuthDependency('system:projectNode:list')],
)
async def get_system_project_node_list(
    request: Request,
    project_node_page_query: Annotated[ProjectNodePageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    project_node_page_query_result = await ProjectNodeService.get_project_node_list_services(
        query_db, project_node_page_query, is_page=True
    )
    logger.info('获取项目流程节点列表成功')
    return ResponseUtil.success(model_content=project_node_page_query_result)


@project_node_controller.get(
    '/project/{project_id}',
    summary='根据项目ID获取节点列表接口',
    description='用于获取指定项目的所有节点',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:projectNode:list')],
)
async def get_project_nodes_by_project_id(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    nodes = await ProjectNodeService.get_project_nodes_by_project_id_services(query_db, project_id)
    logger.info(f'获取项目{project_id}的节点列表成功')
    return ResponseUtil.success(rows=nodes)


@project_node_controller.get(
    '/progress/{project_id}',
    summary='获取项目进度接口',
    description='用于获取指定项目的进度统计',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:projectNode:list')],
)
async def get_project_progress(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    progress = await ProjectNodeService.get_project_progress_services(query_db, project_id)
    logger.info(f'获取项目{project_id}的进度成功')
    return ResponseUtil.success(data=progress)


@project_node_controller.post(
    '',
    summary='新增项目流程节点接口',
    description='用于新增项目流程节点',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:projectNode:add')],
)
@Log(title='项目流程节点', business_type=BusinessType.INSERT)
async def add_system_project_node(
    request: Request,
    add_project_node: ProjectNodeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_project_node.created_by = current_user.user.user_id
    add_project_node.created_at = datetime.now()
    await ProjectNodeService.add_project_node_services(query_db, add_project_node, current_user.user.user_id)
    logger.info('新增项目流程节点成功')
    return ResponseUtil.success(msg='新增成功')


@project_node_controller.post(
    '/batch',
    summary='批量新增项目流程节点接口',
    description='用于批量新增项目流程节点',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:projectNode:add')],
)
@Log(title='项目流程节点', business_type=BusinessType.INSERT)
async def batch_add_system_project_node(
    request: Request,
    nodes: list[ProjectNodeModel],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProjectNodeService.batch_add_project_nodes_services(query_db, nodes, current_user.user.user_id)
    logger.info('批量新增项目流程节点成功')
    return ResponseUtil.success(msg='新增成功')


@project_node_controller.put(
    '',
    summary='编辑项目流程节点接口',
    description='用于编辑项目流程节点',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:projectNode:edit')],
)
@Log(title='项目流程节点', business_type=BusinessType.UPDATE)
async def edit_system_project_node(
    request: Request,
    edit_project_node: ProjectNodeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_project_node.updated_at = datetime.now()
    edit_project_node.updated_by = current_user.user.user_id
    await ProjectNodeService.edit_project_node_services(query_db, edit_project_node, current_user.user.user_id)
    logger.info('编辑项目流程节点成功')
    return ResponseUtil.success(msg='修改成功')


@project_node_controller.put(
    '/progress',
    summary='更新节点进度接口',
    description='用于更新项目节点的进度状态',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:projectNode:edit')],
)
@Log(title='项目流程节点', business_type=BusinessType.UPDATE)
async def update_project_node_progress(
    request: Request,
    progress_data: ProjectNodeProgressModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProjectNodeService.update_project_node_progress_services(
        query_db, progress_data, current_user.user.user_id
    )
    logger.info('更新项目节点进度成功')
    return ResponseUtil.success(msg='更新成功')


@project_node_controller.delete(
    '/{project_node_ids}',
    summary='删除项目流程节点接口',
    description='用于删除项目流程节点',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:projectNode:remove')],
)
@Log(title='项目流程节点', business_type=BusinessType.DELETE)
async def delete_system_project_node(
    request: Request,
    project_node_ids: Annotated[str, Path(description='需要删除的项目流程节点ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_project_node = DeleteProjectNodeModel(ids=project_node_ids)
    await ProjectNodeService.delete_project_node_services(query_db, delete_project_node)
    logger.info('删除项目流程节点成功')
    return ResponseUtil.success(msg='删除成功')


@project_node_controller.get(
    '/{project_node_id}',
    summary='获取项目流程节点详情接口',
    description='用于获取指定项目流程节点的详情信息',
    response_model=DynamicResponseModel[ProjectNodeModel],
    dependencies=[UserInterfaceAuthDependency('system:projectNode:query')],
)
async def query_detail_system_project_node(
    request: Request,
    project_node_id: Annotated[int, Path(description='项目流程节点ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_project_node_result = await ProjectNodeService.get_project_node_detail_services(
        query_db, project_node_id
    )
    logger.info(f'获取project_node_id为{project_node_id}的信息成功')
    project_node_model = (
        ProjectNodeModel.model_validate(detail_project_node_result) if detail_project_node_result else None
    )
    return ResponseUtil.success(model_content=project_node_model)
