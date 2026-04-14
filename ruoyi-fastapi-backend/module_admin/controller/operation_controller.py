from typing import Annotated

from fastapi import Depends, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.operation_vo import DeleteOperationModel, OperationModel, OperationPageQueryModel
from module_admin.service.operation_service import OperationService
from utils.response_util import ResponseUtil

operation_controller = APIRouterPro(
    prefix='/system/operation', order_num=11, tags=['工序管理'], dependencies=[PreAuthDependency()]
)

@operation_controller.get('/list', response_model=PageResponseModel[OperationModel])
async def list_operation(
    request: Request,
    query: Annotated[OperationPageQueryModel, Query()],
    db: Annotated[AsyncSession, DBSessionDependency()],
):
    """
    分页查询工序列表
    """
    operation_list = await OperationService.get_operation_list_services(db, query, is_page=True)
    return ResponseUtil.success(model_content=operation_list)

@operation_controller.get('/{operation_id}', response_model=DynamicResponseModel[OperationModel])
async def get_operation(
    request: Request,
    operation_id: int,
    db: Annotated[AsyncSession, DBSessionDependency()],
):
    """
    获取工序详细信息
    """
    operation = await OperationService.get_operation_detail_services(db, operation_id)
    operation_model = OperationModel.model_validate(operation) if operation else None
    return ResponseUtil.success(model_content=operation_model)

@operation_controller.post('', response_model=ResponseBaseModel)
async def add_operation(
    request: Request,
    operation: OperationModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
):
    """
    新增工序
    """
    await OperationService.add_operation_services(db, operation)
    return ResponseUtil.success(msg='新增成功')

@operation_controller.put('', response_model=ResponseBaseModel)
async def update_operation(
    request: Request,
    operation: OperationModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
):
    """
    修改工序
    """
    await OperationService.edit_operation_services(db, operation)
    return ResponseUtil.success(msg='修改成功')

@operation_controller.delete('/{operation_ids}', response_model=ResponseBaseModel)
async def delete_operation(
    request: Request,
    operation_ids: str,
    db: Annotated[AsyncSession, DBSessionDependency()],
):
    """
    删除工序
    """
    await OperationService.delete_operation_services(db, DeleteOperationModel(ids=operation_ids))
    return ResponseUtil.success(msg='删除成功')
