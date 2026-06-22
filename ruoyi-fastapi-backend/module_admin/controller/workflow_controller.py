import json

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession
from config.get_db import get_db
from common.vo import ResponseBaseModel
from common.router import APIRouterPro
from module_admin.entity.vo.workflow_vo import (
    ProcessDefinitionModel, ProcessDefinitionPageQueryModel,
    NodeDefinitionModel, ProcessInstancePageQueryModel,
    TodoTaskPageQueryModel, StartProcessModel, ApproveModel, DeleteProcessDefinitionModel,
    CcTaskPageQueryModel
)
from module_admin.service.workflow_service import WorkflowService
from module_admin.service.login_service import LoginService
from module_admin.entity.vo.user_vo import CurrentUserModel
from utils.response_util import ResponseUtil

workflow_controller = APIRouterPro(prefix='/workflow', tags=['审批管理'])


class WorkbenchReminderAckModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    signature: str
    item_keys: list[str] = Field(default_factory=list, alias='itemKeys')


def _decode_workbench_reminder_ack(value) -> dict:
    if isinstance(value, bytes):
        value = value.decode('utf-8', errors='ignore')
    if not value:
        return {}
    try:
        payload = json.loads(value)
        return payload if isinstance(payload, dict) else {'signature': str(value)}
    except Exception:
        return {'signature': str(value)}


def _split_workbench_reminder_item_keys(value: str | None) -> list[str]:
    return [item.strip() for item in str(value or '').split(',') if item.strip()]


def _current_user_display_name(current_user: CurrentUserModel) -> str:
    user = current_user.user
    return (
        getattr(user, 'nick_name', None)
        or getattr(user, 'user_name', None)
        or str(getattr(user, 'user_id', '') or '')
    )


@workflow_controller.get('/process/list', response_model=ResponseBaseModel)
async def list_process_definition(
    query: ProcessDefinitionPageQueryModel = Depends(),
    db: AsyncSession = Depends(get_db)
):
    result = await WorkflowService.get_process_definition_list_services(db, query)
    return ResponseUtil.success(model_content=result)


@workflow_controller.get('/process/{process_id}', response_model=ResponseBaseModel)
async def get_process_definition(process_id: int, db: AsyncSession = Depends(get_db)):
    result = await WorkflowService.get_process_definition_detail_services(db, process_id)
    if not result:
        return ResponseUtil.error(msg='流程定义不存在')
    return ResponseUtil.success(data=result)


@workflow_controller.get('/process/{process_code}/launchConfig', response_model=ResponseBaseModel)
async def get_process_launch_config(process_code: str, db: AsyncSession = Depends(get_db)):
    result = await WorkflowService.get_launch_config_services(db, process_code)
    if not result:
        return ResponseUtil.error(msg='流程定义不存在')
    return ResponseUtil.success(data=result.model_dump(by_alias=True))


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
            _current_user_display_name(current_user)
        )
        await db.commit()
        return ResponseUtil.success(msg='提交审批成功')
    except ValueError as e:
        await db.rollback()
        return ResponseUtil.error(msg=str(e))


@workflow_controller.post('/instances/start', response_model=ResponseBaseModel)
async def start_process_instance(
    start_data: StartProcessModel,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    try:
        instance = await WorkflowService.start_process_services(
            db, start_data,
            current_user.user.user_id,
            _current_user_display_name(current_user)
        )
        await db.commit()
        return ResponseUtil.success(data={
            'instanceId': instance.id,
            'status': instance.status,
            'currentNode': {
                'nodeId': instance.current_node_id,
                'nodeName': instance.current_node_name,
            },
        }, msg='提交审批成功')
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
            _current_user_display_name(current_user),
            current_user.user.admin
        )
        await db.commit()
        return ResponseUtil.success(msg='处理成功')
    except ValueError as e:
        await db.rollback()
        return ResponseUtil.error(msg=str(e))


@workflow_controller.post('/tasks/{task_id}/approve', response_model=ResponseBaseModel)
async def approve_task(
    task_id: int,
    approve_data: ApproveModel | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    try:
        payload = approve_data or ApproveModel(taskId=task_id, action='approve')
        payload.task_id = task_id
        payload.action = 'approve'
        await WorkflowService.approve_services(
            db,
            payload,
            current_user.user.user_id,
            _current_user_display_name(current_user),
            current_user.user.admin
        )
        await db.commit()
        return ResponseUtil.success(msg='审批通过')
    except ValueError as e:
        await db.rollback()
        return ResponseUtil.error(msg=str(e))


@workflow_controller.post('/tasks/{task_id}/reject', response_model=ResponseBaseModel)
async def reject_task(
    task_id: int,
    approve_data: ApproveModel | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    try:
        payload = approve_data or ApproveModel(taskId=task_id, action='reject')
        payload.task_id = task_id
        payload.action = 'reject'
        await WorkflowService.approve_services(
            db,
            payload,
            current_user.user.user_id,
            _current_user_display_name(current_user),
            current_user.user.admin
        )
        await db.commit()
        return ResponseUtil.success(msg='审批驳回')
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
        db, query, current_user.user.user_id, current_user.user.admin
    )
    return ResponseUtil.success(model_content=result)


@workflow_controller.get('/workbenchReminder/ack', response_model=ResponseBaseModel)
async def get_workbench_reminder_ack(
    request: Request,
    signature: str = Query(default=''),
    item_keys: str = Query(default='', alias='itemKeys'),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    user_id = current_user.user.user_id
    redis_key = f'workflow:workbench_reminder_ack:{user_id}'
    stored_payload = _decode_workbench_reminder_ack(await request.app.state.redis.get(redis_key))
    stored_signature = str(stored_payload.get('signature') or '')
    stored_item_keys = set(stored_payload.get('itemKeys') or stored_payload.get('item_keys') or [])
    current_item_keys = set(_split_workbench_reminder_item_keys(item_keys))
    acknowledged = bool(signature and stored_signature == signature)
    if current_item_keys and stored_item_keys and current_item_keys.issubset(stored_item_keys):
        acknowledged = True
    return ResponseUtil.success(data={
        'acknowledged': acknowledged,
        'signature': stored_signature,
        'itemKeys': list(stored_item_keys)
    })


@workflow_controller.post('/workbenchReminder/ack', response_model=ResponseBaseModel)
async def acknowledge_workbench_reminder(
    payload: WorkbenchReminderAckModel,
    request: Request,
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    signature = (payload.signature or '').strip()
    if not signature:
        return ResponseUtil.error(msg='待办提醒签名不能为空')
    user_id = current_user.user.user_id
    redis_key = f'workflow:workbench_reminder_ack:{user_id}'
    await request.app.state.redis.set(redis_key, json.dumps({
        'signature': signature,
        'itemKeys': payload.item_keys,
    }, ensure_ascii=False))
    return ResponseUtil.success(data={'acknowledged': True})


@workflow_controller.get('/myApplication', response_model=ResponseBaseModel)
async def get_my_application_list(
    query: ProcessInstancePageQueryModel = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    result = await WorkflowService.get_my_application_list_services(
        db, query, current_user.user.user_id
    )
    return ResponseUtil.success(model_content=result)


@workflow_controller.get('/myCc', response_model=ResponseBaseModel)
async def get_my_cc_list(
    query: CcTaskPageQueryModel = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    result = await WorkflowService.get_my_cc_list_services(
        db, query, current_user.user.user_id
    )
    return ResponseUtil.success(model_content=result)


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


@workflow_controller.get('/instances/{instance_id}/progress', response_model=ResponseBaseModel)
async def get_process_instance_progress(instance_id: int, db: AsyncSession = Depends(get_db)):
    result = await WorkflowService.get_process_progress_services(db, instance_id)
    if not result:
        return ResponseUtil.error(msg='审批实例不存在')
    return ResponseUtil.success(data=result)


@workflow_controller.get('/business/{business_type}/{business_id}/progress', response_model=ResponseBaseModel)
async def get_business_process_progress(
    business_type: str,
    business_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await WorkflowService.get_business_progress_services(db, business_type, business_id)
    if not result:
        return ResponseUtil.error(msg='审批实例不存在')
    return ResponseUtil.success(data=result)


@workflow_controller.get('/roles/{role_id}/users', response_model=ResponseBaseModel)
async def get_role_users(role_id: int, db: AsyncSession = Depends(get_db)):
    result = await WorkflowService.get_role_users_services(db, role_id)
    return ResponseUtil.success(data=result)
