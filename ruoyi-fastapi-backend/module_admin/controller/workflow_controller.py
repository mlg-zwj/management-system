from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from config.get_db import get_db
from common.vo import ResponseBaseModel
from common.router import APIRouterPro
from module_admin.entity.vo.workflow_vo import (
    ProcessDefinitionModel, ProcessDefinitionPageQueryModel,
    NodeDefinitionModel, ProcessInstancePageQueryModel,
    TodoTaskPageQueryModel, StartProcessModel, ApproveModel, DeleteProcessDefinitionModel
)
from module_admin.service.workflow_service import WorkflowService
from module_admin.service.login_service import LoginService
from module_admin.entity.vo.user_vo import CurrentUserModel
from utils.response_util import ResponseUtil

workflow_controller = APIRouterPro(prefix='/workflow', tags=['审批管理'])


@workflow_controller.get('/process/list', response_model=ResponseBaseModel)
async def list_process_definition(
    query: ProcessDefinitionPageQueryModel = Depends(),
    db: AsyncSession = Depends(get_db)
):
    result = await WorkflowService.get_process_definition_list_services(db, query)
    return ResponseUtil.success(rows=result.rows)


@workflow_controller.get('/process/{process_id}', response_model=ResponseBaseModel)
async def get_process_definition(process_id: int, db: AsyncSession = Depends(get_db)):
    result = await WorkflowService.get_process_definition_detail_services(db, process_id)
    if not result:
        return ResponseUtil.error(msg='流程定义不存在')
    return ResponseUtil.success(data=result)


@workflow_controller.post('/process', response_model=ResponseBaseModel)
async def add_process_definition(
    process: ProcessDefinitionModel,
    nodes: list[NodeDefinitionModel],
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    try:
        await WorkflowService.add_process_definition_services(
            db, process, nodes, current_user.user.user_id
        )
        await db.commit()
        return ResponseUtil.success(msg='添加成功')
    except ValueError as e:
        await db.rollback()
        return ResponseUtil.error(msg=str(e))


@workflow_controller.put('/process', response_model=ResponseBaseModel)
async def update_process_definition(
    process: ProcessDefinitionModel,
    nodes: list[NodeDefinitionModel],
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    try:
        await WorkflowService.update_process_definition_services(
            db, process, nodes, current_user.user.user_id
        )
        await db.commit()
        return ResponseUtil.success(msg='修改成功')
    except ValueError as e:
        await db.rollback()
        return ResponseUtil.error(msg=str(e))


@workflow_controller.delete('/process', response_model=ResponseBaseModel)
async def delete_process_definition(
    delete_data: DeleteProcessDefinitionModel,
    db: AsyncSession = Depends(get_db)
):
    process_ids = [int(x) for x in delete_data.ids.split(',')]
    await WorkflowService.delete_process_definition_services(db, process_ids)
    await db.commit()
    return ResponseUtil.success(msg='删除成功')


@workflow_controller.post('/start', response_model=ResponseBaseModel)
async def start_process(
    start_data: StartProcessModel,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    try:
        await WorkflowService.start_process_services(
            db, start_data,
            current_user.user.user_id,
            current_user.user.user_name
        )
        await db.commit()
        return ResponseUtil.success(msg='提交审批成功')
    except ValueError as e:
        await db.rollback()
        return ResponseUtil.error(msg=str(e))


@workflow_controller.post('/approve', response_model=ResponseBaseModel)
async def approve(
    approve_data: ApproveModel,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    try:
        await WorkflowService.approve_services(
            db, approve_data,
            current_user.user.user_id,
            current_user.user.user_name
        )
        await db.commit()
        return ResponseUtil.success(msg='处理成功')
    except ValueError as e:
        await db.rollback()
        return ResponseUtil.error(msg=str(e))


@workflow_controller.post('/cancel/{instance_id}', response_model=ResponseBaseModel)
async def cancel_process(
    instance_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    try:
        await WorkflowService.cancel_process_services(
            db, instance_id, current_user.user.user_id
        )
        await db.commit()
        return ResponseUtil.success(msg='撤销成功')
    except ValueError as e:
        await db.rollback()
        return ResponseUtil.error(msg=str(e))


@workflow_controller.get('/myTodo', response_model=ResponseBaseModel)
async def get_my_todo_list(
    query: TodoTaskPageQueryModel = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    result = await WorkflowService.get_my_todo_list_services(
        db, query, current_user.user.user_id
    )
    return ResponseUtil.success(rows=result.rows)


@workflow_controller.get('/myApplication', response_model=ResponseBaseModel)
async def get_my_application_list(
    query: ProcessInstancePageQueryModel = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    result = await WorkflowService.get_my_application_list_services(
        db, query, current_user.user.user_id
    )
    return ResponseUtil.success(rows=result.rows)


@workflow_controller.get('/records/{instance_id}', response_model=ResponseBaseModel)
async def get_approval_records(instance_id: int, db: AsyncSession = Depends(get_db)):
    records = await WorkflowService.get_approval_records_services(db, instance_id)
    return ResponseUtil.success(data=records)


@workflow_controller.get('/instance/{instance_id}', response_model=ResponseBaseModel)
async def get_process_instance_detail(instance_id: int, db: AsyncSession = Depends(get_db)):
    result = await WorkflowService.get_process_instance_detail_services(db, instance_id)
    if not result:
        return ResponseUtil.error(msg='审批实例不存在')
    return ResponseUtil.success(data=result)
