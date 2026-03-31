from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from config.get_db import get_db
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel, ResultModel
from common.router import APIRouterPro
from module_admin.entity.vo.production_schedule_vo import (
    ProductionScheduleModel,
    ProductionSchedulePageQueryModel,
    DeleteProductionScheduleModel,
    ProductionScheduleDetailModel,
    ProductionScheduleDetailPageQueryModel,
    AutoScheduleRequestModel,
    BackwardScheduleRequestModel,
    ScheduleResultModel,
    GanttDataModel,
    ScheduledTaskModel,
    ScheduleConflictModel,
)
from module_admin.service.production_schedule_service import (
    ProductionScheduleService,
    ProductionScheduleDetailService,
    MoldForScheduleService,
)
from module_admin.service.scheduling_algorithm_service import ProductionSchedulingAlgorithm
from utils.response_util import ResponseUtil

production_schedule_controller = APIRouterPro(prefix='/system/productionSchedule', tags=['排产管理'])


@production_schedule_controller.get('/list', response_model=PageResponseModel[ProductionScheduleModel])
async def list_production_schedule(
    query: ProductionSchedulePageQueryModel = Query(),
    db: AsyncSession = Depends(get_db)
):
    result = await ProductionScheduleService.get_list_services(db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@production_schedule_controller.get('/{id}', response_model=DynamicResponseModel[ProductionScheduleModel])
async def get_production_schedule(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await ProductionScheduleService.get_detail_services(db, id)
    model = ProductionScheduleModel.model_validate(result) if result else None
    return ResponseUtil.success(model_content=model)


@production_schedule_controller.post('', response_model=ResponseBaseModel)
async def add_production_schedule(
    model: ProductionScheduleModel,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleService.add_services(db, model)
    return ResponseUtil.success(msg='新增成功')


@production_schedule_controller.put('', response_model=ResponseBaseModel)
async def update_production_schedule(
    model: ProductionScheduleModel,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleService.edit_services(db, model)
    return ResponseUtil.success(msg='修改成功')


@production_schedule_controller.delete('/{ids}', response_model=ResponseBaseModel)
async def delete_production_schedule(
    ids: str,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleService.delete_services(db, DeleteProductionScheduleModel(ids=ids))
    return ResponseUtil.success(msg='删除成功')


@production_schedule_controller.put('/{id}/confirm', response_model=ResponseBaseModel)
async def confirm_production_schedule(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleService.confirm_services(db, id)
    return ResponseUtil.success(msg='确认成功')


@production_schedule_controller.put('/{id}/cancel', response_model=ResponseBaseModel)
async def cancel_production_schedule(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleService.cancel_services(db, id)
    return ResponseUtil.success(msg='取消成功')


@production_schedule_controller.get('/molds/available', response_model=ResultModel)
async def get_available_molds(
    db: AsyncSession = Depends(get_db)
):
    result = await MoldForScheduleService.get_material_complete_molds_services(db)
    return ResultModel.ok(result)


@production_schedule_controller.get('/{schedule_id}/details', response_model=ResultModel)
async def get_schedule_details(
    schedule_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await ProductionScheduleDetailService.get_list_by_schedule_id_services(db, schedule_id)
    return ResultModel.ok(result)


@production_schedule_controller.post('/details', response_model=ResponseBaseModel)
async def add_schedule_detail(
    model: ProductionScheduleDetailModel,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleDetailService.add_services(db, model)
    return ResponseUtil.success(msg='新增成功')


@production_schedule_controller.post('/details/batch', response_model=ResponseBaseModel)
async def batch_add_schedule_details(
    models: list[ProductionScheduleDetailModel],
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleDetailService.batch_add_services(db, models)
    return ResponseUtil.success(msg='批量新增成功')


@production_schedule_controller.put('/details', response_model=ResponseBaseModel)
async def update_schedule_detail(
    model: ProductionScheduleDetailModel,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleDetailService.edit_services(db, model)
    return ResponseUtil.success(msg='修改成功')


@production_schedule_controller.delete('/details/{ids}', response_model=ResponseBaseModel)
async def delete_schedule_detail(
    ids: str,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleDetailService.delete_services(db, ids)
    return ResponseUtil.success(msg='删除成功')


@production_schedule_controller.put('/details/{detail_id}/start', response_model=ResponseBaseModel)
async def start_production(
    detail_id: int,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleDetailService.start_production_services(db, detail_id)
    return ResponseUtil.success(msg='开始生产成功')


@production_schedule_controller.put('/details/{detail_id}/complete', response_model=ResponseBaseModel)
async def complete_production(
    detail_id: int,
    db: AsyncSession = Depends(get_db)
):
    await ProductionScheduleDetailService.complete_production_services(db, detail_id)
    return ResponseUtil.success(msg='完成生产成功')


@production_schedule_controller.post('/algorithm/auto', response_model=DynamicResponseModel[ScheduleResultModel])
async def auto_schedule(
    request: AutoScheduleRequestModel,
    db: AsyncSession = Depends(get_db)
):
    result = await ProductionSchedulingAlgorithm.auto_schedule(
        db,
        mold_ids=request.mold_ids,
        start_time=request.start_time
    )
    tasks = [
        ScheduledTaskModel(
            part_id=t.part_id,
            part_no=t.part_no,
            part_name=t.part_name,
            mold_id=t.mold_id,
            mold_no=t.mold_no,
            mold_name=t.mold_name,
            operation_id=t.operation_id,
            operation_no=t.operation_no,
            operation_name=t.operation_name,
            process_id=t.process_id,
            process_name=t.process_name,
            estimated_hours=t.estimated_hours,
            priority=t.priority,
            delivery_date=t.delivery_date,
            sequence=t.sequence,
            planned_start_time=t.planned_start_time,
            planned_end_time=t.planned_end_time,
            assigned_equipment_id=t.assigned_equipment_id,
            assigned_equipment_name=t.assigned_equipment_name,
        )
        for t in result.tasks
    ]
    conflicts = [
        ScheduleConflictModel(
            part_no=c.get('part_no'),
            operation_name=c.get('operation_name'),
            reason=c.get('reason'),
        )
        for c in result.conflicts
    ]
    schedule_result = ScheduleResultModel(
        success=result.success,
        tasks=tasks,
        conflicts=conflicts,
        message=result.message,
    )
    return ResponseUtil.success(model_content=schedule_result)


@production_schedule_controller.post('/algorithm/backward', response_model=DynamicResponseModel[ScheduleResultModel])
async def backward_schedule(
    request: BackwardScheduleRequestModel,
    db: AsyncSession = Depends(get_db)
):
    result = await ProductionSchedulingAlgorithm.backward_schedule(
        db,
        mold_ids=request.mold_ids,
        delivery_date=request.delivery_date
    )
    tasks = [
        ScheduledTaskModel(
            part_id=t.part_id,
            part_no=t.part_no,
            part_name=t.part_name,
            mold_id=t.mold_id,
            mold_no=t.mold_no,
            mold_name=t.mold_name,
            operation_id=t.operation_id,
            operation_no=t.operation_no,
            operation_name=t.operation_name,
            process_id=t.process_id,
            process_name=t.process_name,
            estimated_hours=t.estimated_hours,
            priority=t.priority,
            delivery_date=t.delivery_date,
            sequence=t.sequence,
            planned_start_time=t.planned_start_time,
            planned_end_time=t.planned_end_time,
            assigned_equipment_id=t.assigned_equipment_id,
            assigned_equipment_name=t.assigned_equipment_name,
        )
        for t in result.tasks
    ]
    conflicts = [
        ScheduleConflictModel(
            part_no=c.get('part_no'),
            operation_name=c.get('operation_name'),
            reason=c.get('reason'),
        )
        for c in result.conflicts
    ]
    schedule_result = ScheduleResultModel(
        success=result.success,
        tasks=tasks,
        conflicts=conflicts,
        message=result.message,
    )
    return ResponseUtil.success(model_content=schedule_result)


@production_schedule_controller.post('/algorithm/gantt', response_model=DynamicResponseModel[GanttDataModel])
async def generate_gantt(
    request: AutoScheduleRequestModel,
    db: AsyncSession = Depends(get_db)
):
    result = await ProductionSchedulingAlgorithm.auto_schedule(
        db,
        mold_ids=request.mold_ids,
        start_time=request.start_time
    )
    gantt_data = ProductionSchedulingAlgorithm.generate_gantt_data(result.tasks)
    return ResponseUtil.success(model_content=GanttDataModel.model_validate(gantt_data))
