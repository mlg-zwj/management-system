from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from config.get_db import get_db
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel, ResultModel
from module_admin.service.operation_service import OperationService
from module_admin.entity.vo.operation_vo import OperationModel, OperationPageQueryModel, DeleteOperationModel
from utils.response_util import ResponseUtil

operation_controller = APIRouterPro(prefix='/system/operation', tags=['工序管理'])

@operation_controller.get('/list', response_model=PageResponseModel[OperationModel])
async def list_operation(
    query: OperationPageQueryModel = Query(),
    db: AsyncSession = Depends(get_db)
):
    """
    分页查询工序列表
    """
    operation_list = await OperationService.get_operation_list_services(db, query, is_page=True)
    return ResponseUtil.success(model_content=operation_list)

@operation_controller.get('/{operation_id}', response_model=DynamicResponseModel[OperationModel])
async def get_operation(
    operation_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取工序详细信息
    """
    operation = await OperationService.get_operation_detail_services(db, operation_id)
    operation_model = OperationModel.model_validate(operation) if operation else None
    return ResponseUtil.success(model_content=operation_model)

@operation_controller.post('', response_model=ResponseBaseModel)
async def add_operation(
    operation: OperationModel,
    db: AsyncSession = Depends(get_db)
):
    """
    新增工序
    """
    await OperationService.add_operation_services(db, operation)
    return ResponseUtil.success(msg='新增成功')

@operation_controller.put('', response_model=ResponseBaseModel)
async def update_operation(
    operation: OperationModel,
    db: AsyncSession = Depends(get_db)
):
    """
    修改工序
    """
    await OperationService.edit_operation_services(db, operation)
    return ResponseUtil.success(msg='修改成功')

@operation_controller.delete('/{operation_ids}', response_model=ResponseBaseModel)
async def delete_operation(
    operation_ids: str,
    db: AsyncSession = Depends(get_db)
):
    """
    删除工序
    """
    await OperationService.delete_operation_services(db, DeleteOperationModel(ids=operation_ids))
    return ResponseUtil.success(msg='删除成功')
