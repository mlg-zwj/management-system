from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from config.get_db import get_db
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel, ResultModel
from module_admin.service.process_service import ProcessService
from module_admin.entity.vo.process_vo import ProcessModel, ProcessPageQueryModel, DeleteProcessModel
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from utils.response_util import ResponseUtil

process_controller = APIRouterPro(prefix='/system/process', tags=['工艺管理'])

@process_controller.get('/list', response_model=PageResponseModel[ProcessModel])
async def list_process(
    query: ProcessPageQueryModel = Query(),
    db: AsyncSession = Depends(get_db)
):
    """
    分页查询工艺列表
    """
    process_list = await ProcessService.get_process_list_services(db, query, is_page=True)
    return ResponseUtil.success(model_content=process_list)

@process_controller.get('/{process_id}', response_model=DynamicResponseModel[ProcessModel])
async def get_process(
    process_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取工艺详细信息
    """
    process = await ProcessService.get_process_detail_services(db, process_id)
    process_model = ProcessModel.model_validate(process) if process else None
    return ResponseUtil.success(model_content=process_model)

@process_controller.get('/numbers/all', response_model=ResultModel)
async def get_all_process_numbers(
    db: AsyncSession = Depends(get_db)
):
    """
    获取所有工艺编号（包括已删除的）
    """
    numbers = await ProcessService.get_all_process_numbers_services(db)
    return ResultModel.ok(numbers)

@process_controller.post('', response_model=DynamicResponseModel[ProcessModel])
async def add_process(
    process: ProcessModel,
    db: AsyncSession = Depends(get_db)
):
    """
    新增工艺
    """
    new_process = await ProcessService.add_process_services(db, process)
    process_model = ProcessModel.model_validate(new_process) if new_process else None
    return ResponseUtil.success(model_content=process_model, msg='新增成功')

@process_controller.put('', response_model=ResponseBaseModel)
async def update_process(
    process: ProcessModel,
    db: AsyncSession = Depends(get_db)
):
    """
    修改工艺
    """
    await ProcessService.edit_process_services(db, process)
    return ResponseUtil.success(msg='修改成功')

@process_controller.delete('/{process_ids}', response_model=ResponseBaseModel)
async def delete_process(
    process_ids: str,
    db: AsyncSession = Depends(get_db)
):
    """
    删除工艺
    """
    await ProcessService.delete_process_services(db, DeleteProcessModel(ids=process_ids))
    return ResponseUtil.success(msg='删除成功')

@process_controller.get('/{process_id}/operations', response_model=ResultModel)
async def get_process_operations(
    process_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取工艺关联的工序列表
    """
    operations = await ProcessService.get_process_operations_services(db, process_id)
    return ResultModel.ok(operations)

@process_controller.put('/{process_id}/operations', response_model=ResultModel)
async def update_process_operations(
    process_id: int,
    operations: list[ProcessOperationModel],
    db: AsyncSession = Depends(get_db)
):
    """
    更新工艺关联的工序列表
    """
    await ProcessService.update_process_operations_services(db, process_id, operations)
    return ResultModel.ok()
