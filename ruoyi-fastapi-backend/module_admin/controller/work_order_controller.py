from datetime import datetime
from typing import Annotated, Any
from urllib.parse import quote

from fastapi import Path, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel, DynamicResponseModel, ResultModel
from module_admin.entity.vo.work_order_vo import (
    GenerateWorkOrderModel,
    ScheduleFailureModel,
    ScheduleWritebackModel,
    WorkOrderAbnormalSubmitModel,
    WorkOrderCandidateQueryModel,
    WorkOrderDesignImpactModel,
    WorkOrderReworkCreateModel,
    WorkOrderRescheduleHandleModel,
    WorkOrderRescheduleRequestModel,
    WorkOrderModel,
    WorkOrderPageQueryModel,
    DeleteWorkOrderModel,
    WorkOrderCandidateModel,
    WorkOrderMaterialActionSubmitModel,
    WorkOrderArchiveModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.work_order_service import WorkOrderService
from utils.common_util import bytes2file_response
from utils.log_util import logger
from utils.response_util import ResponseUtil


def resolve_frontend_base_url(request: Request) -> str:
    origin = str(request.headers.get('origin') or '').strip().rstrip('/')
    if origin:
        return origin
    referer = str(request.headers.get('referer') or '').strip()
    if referer:
        return referer.split('/#/', 1)[0].split('/production/', 1)[0].split('/scan/', 1)[0].rstrip('/')
    return str(request.base_url).rstrip('/')


work_order_controller = APIRouterPro(
    prefix='/production/workOrder', order_num=30, tags=['生产管理-工单管理'], dependencies=[PreAuthDependency()]
)


@work_order_controller.get(
    '/list',
    summary='获取工单分页列表接口',
    description='用于获取工单分页列表',
    response_model=PageResponseModel[WorkOrderModel],
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_work_order_list(
    request: Request,
    work_order_page_query: Annotated[WorkOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    work_order_page_query_result = await WorkOrderService.get_work_order_list_services(
        query_db, work_order_page_query, is_page=True
    )
    logger.info('获取工单列表成功')
    return ResponseUtil.success(model_content=work_order_page_query_result)


@work_order_controller.get(
    '/pending/list',
    summary='获取待排产工单分页列表接口',
    description='用于排产组获取待排产工单',
    response_model=PageResponseModel[WorkOrderModel],
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_pending_schedule_work_order_list(
    request: Request,
    work_order_page_query: Annotated[WorkOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    work_order_page_query_result = await WorkOrderService.get_pending_schedule_work_order_list_services(
        query_db, work_order_page_query, is_page=True
    )
    logger.info('获取待排产工单列表成功')
    return ResponseUtil.success(model_content=work_order_page_query_result)


@work_order_controller.get(
    '/overview',
    summary='获取工单管理概览接口',
    description='用于获取工单管理页顶部看板概览数据',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_work_order_board_overview(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    period_type: Annotated[str | None, Query(description='时间范围：today/yesterday/week/month/7days/30days')] = None,
) -> Response:
    result = await WorkOrderService.get_work_order_board_overview_services(query_db, period_type)
    logger.info('获取工单管理概览成功')
    return ResultModel.ok(result)


@work_order_controller.get(
    '/bom-overview',
    summary='获取工单管理齐套概览接口',
    description='用于获取工单管理页顶部的 BOM 齐套、缺料与阻塞统计',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_work_order_board_bom_overview(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await WorkOrderService.get_work_order_board_bom_overview_services(query_db)
    logger.info('获取工单管理 BOM 概览成功')
    return ResultModel.ok(result)


@work_order_controller.post(
    '',
    summary='新增工单接口',
    description='用于新增工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:add')],
)
@Log(title='工单管理', business_type=BusinessType.INSERT)
async def add_work_order(
    request: Request,
    add_work_order: WorkOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_work_order.created_by = current_user.user.user_id
    add_work_order.created_at = datetime.now()
    await WorkOrderService.add_work_order_services(query_db, add_work_order)
    logger.info('新增工单成功')
    return ResponseUtil.success(msg='新增成功')


@work_order_controller.put(
    '',
    summary='编辑工单接口',
    description='用于编辑工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def edit_work_order(
    request: Request,
    edit_work_order: WorkOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_work_order.updated_at = datetime.now()
    edit_work_order.updated_by = current_user.user.user_id
    await WorkOrderService.edit_work_order_services(query_db, edit_work_order)
    logger.info('编辑工单成功')
    return ResponseUtil.success(msg='修改成功')


@work_order_controller.delete(
    '/{work_order_ids}',
    summary='删除工单接口',
    description='用于删除工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:remove')],
)
@Log(title='工单管理', business_type=BusinessType.DELETE)
async def delete_work_order(
    request: Request,
    work_order_ids: Annotated[str, Path(description='需要删除的工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_work_order = DeleteWorkOrderModel(ids=work_order_ids)
    await WorkOrderService.delete_work_order_services(query_db, delete_work_order, current_user.user.user_id)
    logger.info('删除工单成功')
    return ResponseUtil.success(msg='删除成功')


@work_order_controller.get(
    '/candidates',
    summary='获取可生成工单零件列表接口',
    description='用于获取满足齐套和工艺条件的零件列表',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_work_order_candidates(
    request: Request,
    candidate_query: Annotated[WorkOrderCandidateQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    candidate_list = await WorkOrderService.get_work_order_candidate_list_services(query_db, candidate_query)
    logger.info('获取工单候选零件列表成功')
    return ResultModel.ok(candidate_list)


@work_order_controller.post(
    '/generate',
    summary='批量生成工单接口',
    description='按零件工艺展开生成待排产工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:add')],
)
@Log(title='工单管理', business_type=BusinessType.INSERT)
async def generate_work_order(
    request: Request,
    generate_model: GenerateWorkOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    result = await WorkOrderService.generate_work_order_services(
        query_db, generate_model, current_user.user.user_id
    )
    logger.info('批量生成工单成功')
    return ResponseUtil.success(msg='生成成功', data=result)


@work_order_controller.post(
    '/schedule/writeback',
    summary='排产结果回写接口',
    description='用于将排产组的排产结果回写到工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def writeback_schedule(
    request: Request,
    writeback_model: ScheduleWritebackModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    result = await WorkOrderService.writeback_schedule_services(
        query_db, writeback_model, current_user.user.user_id
    )
    logger.info('排产结果回写成功')
    return ResponseUtil.success(msg='回写成功', data=result)


@work_order_controller.post(
    '/schedule/fail',
    summary='排产失败回写接口',
    description='用于回写排产失败结果与冲突原因',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def writeback_schedule_failure(
    request: Request,
    failure_model: ScheduleFailureModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    result = await WorkOrderService.writeback_schedule_failure_services(
        query_db, failure_model, current_user.user.user_id
    )
    logger.info('排产失败回写成功')
    return ResponseUtil.success(msg='回写成功', data=result)


@work_order_controller.post(
    '/abnormal/repair',
    summary='工单发起整修单接口',
    description='用于从工单直接发起整修单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def create_repair_from_work_order(
    request: Request,
    submit_model: WorkOrderAbnormalSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    result = await WorkOrderService.create_repair_order_from_work_order_services(
        query_db,
        submit_model,
        {
            'user_id': current_user.user.user_id,
            'user_name': current_user.user.nick_name or current_user.user.user_name,
            'dept_id': current_user.user.dept_id,
            'is_admin': bool(current_user.user.admin),
        },
    )
    logger.info('工单发起整修单成功')
    return ResponseUtil.success(msg='发起整修成功', data=result)


@work_order_controller.get(
    '/{work_order_id}/design-impact',
    summary='工单设变影响分析接口',
    description='用于分析当前工单受到的设变影响',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:query')],
)
async def analyze_design_change_impact_by_work_order(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    result = await WorkOrderService.analyze_design_change_impact_by_work_order_services(query_db, work_order_id)
    logger.info('工单设变影响分析成功')
    return ResultModel.ok(result)


@work_order_controller.post(
    '/design-impact/mark',
    summary='标记工单设变影响接口',
    description='用于将设变影响结果标记到工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def mark_design_change_impact(
    request: Request,
    impact_model: WorkOrderDesignImpactModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await WorkOrderService.mark_design_change_impact_services(
        query_db, impact_model, current_user.user.user_id
    )
    logger.info('工单设变影响标记成功')
    return ResponseUtil.success(msg='标记成功')


@work_order_controller.post(
    '/rework/create',
    summary='工单派生返工工单接口',
    description='用于基于当前工单创建返工工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.INSERT)
async def create_rework_work_order(
    request: Request,
    rework_model: WorkOrderReworkCreateModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    result = await WorkOrderService.create_rework_work_order_services(
        query_db, rework_model, current_user.user.user_id
    )
    logger.info('工单派生返工工单成功')
    return ResponseUtil.success(msg='返工工单创建成功', data=result)


@work_order_controller.post(
    '/reschedule/request',
    summary='提交工单重排申请接口',
    description='用于提交工单重排申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def submit_reschedule_request(
    request: Request,
    request_model: WorkOrderRescheduleRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await WorkOrderService.submit_reschedule_request_services(
        query_db, request_model, current_user.user.user_id
    )
    logger.info('工单重排申请提交成功')
    return ResponseUtil.success(msg='重排申请已提交')


@work_order_controller.post(
    '/reschedule/handle',
    summary='处理工单重排申请接口',
    description='用于将工单重排申请标记为已处理',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def handle_reschedule_request(
    request: Request,
    handle_model: WorkOrderRescheduleHandleModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    result = await WorkOrderService.handle_reschedule_request_services(
        query_db, handle_model, current_user.user.user_id
    )
    logger.info('工单重排申请处理成功')
    return ResponseUtil.success(msg='重排申请已处理', data=result)


@work_order_controller.get(
    '/{work_order_id}/material-reservations',
    summary='获取工单物料预占明细接口',
    description='用于查看工单占用了哪些物料，以及是否已释放',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:query')],
)
async def get_work_order_material_reservations(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    include_released: Annotated[bool, Query(description='是否包含已释放记录')] = True,
) -> Response:
    result = await WorkOrderService.get_work_order_material_reservations_services(
        query_db, work_order_id, include_released=include_released
    )
    logger.info('获取工单物料预占明细成功')
    return ResultModel.ok(result)


@work_order_controller.get(
    '/{work_order_id}/execution-detail',
    summary='获取工单执行详情接口',
    description='用于获取工单节点化执行详情、预占、报工历史和动作状态',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:query')],
)
async def get_work_order_execution_detail(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    result = await WorkOrderService.get_work_order_execution_detail_services(query_db, work_order_id)
    logger.info('获取工单执行详情成功')
    return ResultModel.ok(result)


@work_order_controller.get(
    '/{work_order_id}/electronic-order',
    summary='获取电子工单数据接口',
    description='用于获取单张工单电子工单预览/导出所需的结构化数据',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:query')],
)
async def get_work_order_electronic_order(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await WorkOrderService.get_work_order_electronic_order_services(
        query_db,
        work_order_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
        base_url=resolve_frontend_base_url(request),
    )
    logger.info('获取电子工单数据成功')
    return ResultModel.ok(result)


@work_order_controller.post(
    '/{work_order_id}/electronic-order/export',
    summary='导出电子工单接口',
    description='用于导出单张工单电子工单 Excel 文件',
    response_class=StreamingResponse,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:query')],
)
@Log(title='工单管理', business_type=BusinessType.EXPORT)
async def export_work_order_electronic_order(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    export_data: dict[str, Any] | None = None,
) -> Response:
    file_bytes, filename = await WorkOrderService.export_work_order_electronic_order_services(
        query_db,
        work_order_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
        base_url=resolve_frontend_base_url(request),
        export_data=export_data,
    )
    headers = {'Content-Disposition': f"attachment; filename*=UTF-8''{quote(filename)}"}
    logger.info('导出电子工单成功')
    return ResponseUtil.streaming(
        data=bytes2file_response(file_bytes),
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers=headers,
    )


@work_order_controller.post(
    '/material-action',
    summary='提交工单物料动作接口',
    description='用于登记工单领料、退料、补料、损耗等动作',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def submit_work_order_material_action(
    request: Request,
    submit_model: WorkOrderMaterialActionSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    result = await WorkOrderService.submit_work_order_material_action_services(
        query_db,
        submit_model,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('提交工单物料动作成功')
    return ResponseUtil.success(msg='提交成功', data=result)


@work_order_controller.post(
    '/archive',
    summary='归档工单接口',
    description='用于归档已完成工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def archive_work_order(
    request: Request,
    archive_model: WorkOrderArchiveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    result = await WorkOrderService.archive_work_order_services(
        query_db,
        archive_model,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('归档工单成功')
    return ResponseUtil.success(msg='归档成功', data=result)


@work_order_controller.get(
    '/workspace/focus-details',
    summary='获取生成工单工作台焦点联动详情接口',
    description='用于按模具聚合返回 BOM 明细与采购联动数据',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_work_order_workspace_focus_details(
    request: Request,
    mold_ids: Annotated[str, Query(alias='moldIds', description='模具ID列表，逗号分隔')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    normalized_mold_ids = [int(item) for item in mold_ids.split(',') if str(item).strip().isdigit()]
    result = await WorkOrderService.get_workspace_focus_details_services(query_db, normalized_mold_ids)
    logger.info('获取生成工单工作台焦点联动详情成功')
    return ResultModel.ok(result)


@work_order_controller.get(
    '/{work_order_id}',
    summary='获取工单详情接口',
    description='用于获取指定工单的详情信息',
    response_model=DynamicResponseModel[WorkOrderModel],
    dependencies=[UserInterfaceAuthDependency('production:workOrder:query')],
)
async def query_detail_work_order(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    work_order = await WorkOrderService.get_work_order_detail_services(query_db, work_order_id)
    logger.info('获取工单详情成功')
    return ResponseUtil.success(data=work_order)
