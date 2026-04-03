from datetime import datetime
from pathlib import Path as FilePath
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel
from config.env import UploadConfig
from module_admin.entity.vo.repair_order_flow_vo import (
    RepairOrderAcceptanceSubmitModel,
    RepairOrderCloseModel,
    RepairOrderCommentActionModel,
    RepairOrderDecisionActionModel,
    RepairOrderFlowDetailModel,
    RepairOrderPlanSubmitModel,
    RepairOrderProgressSubmitModel,
)
from module_admin.entity.vo.repair_order_vo import DeleteRepairOrderModel, RepairOrderModel, RepairOrderPageQueryModel
from module_admin.entity.vo.repair_order_vo import RepairOrderSummaryModel, RepairOrderSummaryQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.repair_order_service import RepairOrderService
from utils.log_util import logger
from utils.response_util import ResponseUtil

repair_order_controller = APIRouterPro(
    prefix='/system/repair', order_num=13, tags=['异常管理-整修单管理'], dependencies=[PreAuthDependency()]
)


def build_operator(current_user: CurrentUserModel) -> dict[str, int | str | None]:
    return {
        'user_id': current_user.user.user_id,
        'user_name': current_user.user.nick_name or current_user.user.user_name,
        'dept_id': current_user.user.dept_id,
        'is_admin': bool(current_user.user.admin),
    }


@repair_order_controller.get(
    '/list',
    summary='获取整修单分页列表接口',
    description='用于获取整修单分页列表',
    response_model=PageResponseModel[RepairOrderModel],
    dependencies=[UserInterfaceAuthDependency('system:repair:list')],
)
async def get_system_repair_order_list(
    request: Request,
    repair_order_page_query: Annotated[RepairOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    repair_order_page_query_result = await RepairOrderService.get_repair_order_list_services(
        query_db, repair_order_page_query, is_page=True
    )
    logger.info('获取整修单列表成功')
    return ResponseUtil.success(model_content=repair_order_page_query_result)


@repair_order_controller.get(
    '/summary',
    summary='获取整修单摘要接口',
    description='用于按项目或零件批量汇总整修单状态',
    response_model=DataResponseModel[list[RepairOrderSummaryModel]],
    dependencies=[UserInterfaceAuthDependency('system:repair:list')],
)
async def get_system_repair_order_summary(
    request: Request,
    summary_query: Annotated[RepairOrderSummaryQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    entity_ids = []
    for item in (summary_query.ids or '').split(','):
        text = item.strip()
        if not text:
            continue
        entity_ids.append(int(text))

    summary_result = await RepairOrderService.get_repair_order_summary_services(
        query_db, summary_query.dimension, entity_ids
    )
    logger.info('获取整修单摘要成功')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in summary_result])


@repair_order_controller.post(
    '',
    summary='新增整修单接口',
    description='用于新增整修单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:add')],
)
@Log(title='整修单管理', business_type=BusinessType.INSERT)
async def add_system_repair_order(
    request: Request,
    add_repair_order: RepairOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_repair_order.created_by = current_user.user.user_id
    db_order = await RepairOrderService.add_repair_order_services(query_db, add_repair_order, build_operator(current_user))
    logger.info('新增整修单成功')
    return ResponseUtil.success(msg='新增成功', data={'id': db_order.id, 'repairNo': db_order.repair_no})


@repair_order_controller.put(
    '',
    summary='编辑整修单接口',
    description='用于编辑整修单基础信息',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:submit')],
)
@Log(title='整修单管理', business_type=BusinessType.UPDATE)
async def edit_system_repair_order(
    request: Request,
    edit_repair_order: RepairOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_repair_order.updated_at = datetime.now()
    edit_repair_order.updated_by = current_user.user.user_id
    await RepairOrderService.edit_repair_order_services(query_db, edit_repair_order, build_operator(current_user))
    logger.info('编辑整修单成功')
    return ResponseUtil.success(msg='修改成功')


@repair_order_controller.delete(
    '/{repair_order_ids}',
    summary='删除整修单接口',
    description='用于删除整修单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:remove')],
)
@Log(title='整修单管理', business_type=BusinessType.DELETE)
async def delete_system_repair_order(
    request: Request,
    repair_order_ids: Annotated[str, Path(description='需要删除的整修单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_repair_order = DeleteRepairOrderModel(ids=repair_order_ids)
    await RepairOrderService.delete_repair_order_services(query_db, delete_repair_order, build_operator(current_user))
    logger.info('删除整修单成功')
    return ResponseUtil.success(msg='删除成功')


@repair_order_controller.get(
    '/{repair_order_id}',
    summary='获取整修单详情接口',
    description='用于获取指定整修单的详细信息',
    response_model=DynamicResponseModel[RepairOrderModel],
    dependencies=[UserInterfaceAuthDependency('system:repair:query')],
)
async def query_detail_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_repair_order_result = await RepairOrderService.get_repair_order_detail_services(query_db, repair_order_id)
    logger.info(f'获取repair_order_id为{repair_order_id}的信息成功')
    repair_order_model = RepairOrderModel.model_validate(detail_repair_order_result) if detail_repair_order_result else None
    return ResponseUtil.success(model_content=repair_order_model)


@repair_order_controller.get(
    '/{repair_order_id}/flow',
    summary='获取整修单流程详情接口',
    description='用于获取指定整修单的流程详情信息',
    response_model=DataResponseModel[RepairOrderFlowDetailModel],
    dependencies=[UserInterfaceAuthDependency('system:repair:query')],
)
async def query_flow_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail = await RepairOrderService.get_repair_order_flow_detail_services(query_db, repair_order_id)
    return ResponseUtil.success(data=detail.model_dump(by_alias=True))


@repair_order_controller.get(
    '/attachment/preview',
    summary='预览整修单附件',
    description='用于预览整修单 Excel、CSV 或文本附件内容',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:query')],
)
async def preview_repair_attachment(
    request: Request,
    resource: Annotated[str, Query(description='附件资源路径')],
) -> Response:
    try:
        import pandas as pd

        normalized_resource = (resource or '').strip()
        if not normalized_resource.startswith(f'{UploadConfig.UPLOAD_PREFIX}/'):
            return ResponseUtil.error(msg='附件路径不合法')

        file_path = FilePath(normalized_resource.replace(UploadConfig.UPLOAD_PREFIX, UploadConfig.UPLOAD_PATH, 1))
        if not file_path.exists():
            return ResponseUtil.error(msg='附件不存在')

        suffix = file_path.suffix.lower()
        if suffix in {'.xlsx', '.xls'}:
            sheets = {}
            xls = pd.ExcelFile(file_path)
            for sheet_name in xls.sheet_names:
                dataframe = pd.read_excel(file_path, sheet_name=sheet_name, dtype=str).fillna('')
                preview_dataframe = dataframe.head(200)
                sheets[sheet_name] = {
                    'columns': preview_dataframe.columns.tolist(),
                    'data': preview_dataframe.to_dict(orient='records'),
                    'total': len(dataframe),
                    'previewCount': len(preview_dataframe),
                    'truncated': len(dataframe) > len(preview_dataframe),
                }
            return ResponseUtil.success(
                data={
                    'type': 'excel',
                    'name': file_path.name,
                    'sheets': sheets,
                }
            )

        if suffix == '.csv':
            dataframe = pd.read_csv(file_path, dtype=str).fillna('')
            preview_dataframe = dataframe.head(200)
            return ResponseUtil.success(
                data={
                    'type': 'excel',
                    'name': file_path.name,
                    'sheets': {
                        'Sheet1': {
                            'columns': preview_dataframe.columns.tolist(),
                            'data': preview_dataframe.to_dict(orient='records'),
                            'total': len(dataframe),
                            'previewCount': len(preview_dataframe),
                            'truncated': len(dataframe) > len(preview_dataframe),
                        }
                    },
                }
            )

        if suffix in {'.txt', '.log'}:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            preview_content = content[:20000]
            return ResponseUtil.success(
                data={
                    'type': 'text',
                    'name': file_path.name,
                    'content': preview_content,
                    'truncated': len(content) > len(preview_content),
                }
            )

        return ResponseUtil.success(
            data={
                'type': 'direct',
                'name': file_path.name,
                'url': normalized_resource,
            }
        )
    except Exception as e:
        logger.error(f'预览整修单附件失败: {e}')
        return ResponseUtil.error(msg=f'预览附件失败: {str(e)}')


@repair_order_controller.post(
    '/{repair_order_id}/submit',
    summary='提交整修单审批',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:submit')],
)
async def submit_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderCommentActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.submit_repair_order_services(query_db, repair_order_id, payload.comment, payload.attachments, build_operator(current_user))
    return ResponseUtil.success(msg='提交审批成功')


@repair_order_controller.post(
    '/{repair_order_id}/approve',
    summary='审批整修单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:approve')],
)
async def approve_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderDecisionActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.approve_repair_order_services(query_db, repair_order_id, payload, build_operator(current_user))
    return ResponseUtil.success(msg='审批操作成功')


@repair_order_controller.post(
    '/{repair_order_id}/plan',
    summary='提交整改方案',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:handle')],
)
async def submit_plan_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderPlanSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.submit_repair_order_plan_services(query_db, repair_order_id, payload, build_operator(current_user))
    return ResponseUtil.success(msg='整改方案提交成功')


@repair_order_controller.post(
    '/{repair_order_id}/plan/review',
    summary='评审整改方案',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:approve')],
)
async def review_plan_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderDecisionActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.review_repair_order_plan_services(query_db, repair_order_id, payload, build_operator(current_user))
    return ResponseUtil.success(msg='方案评审操作成功')


@repair_order_controller.post(
    '/{repair_order_id}/progress',
    summary='上报整改进度',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:handle')],
)
async def progress_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderProgressSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.add_repair_order_progress_services(query_db, repair_order_id, payload, build_operator(current_user))
    return ResponseUtil.success(msg='进度上报成功')


@repair_order_controller.post(
    '/{repair_order_id}/acceptance/submit',
    summary='提交验收',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:handle')],
)
async def submit_acceptance_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderCommentActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.submit_repair_order_acceptance_services(query_db, repair_order_id, payload.comment, build_operator(current_user))
    return ResponseUtil.success(msg='提交验收成功')


@repair_order_controller.post(
    '/{repair_order_id}/acceptance/review',
    summary='执行验收',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:accept')],
)
async def review_acceptance_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderAcceptanceSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.review_repair_order_acceptance_services(query_db, repair_order_id, payload, build_operator(current_user))
    return ResponseUtil.success(msg='验收操作成功')


@repair_order_controller.post(
    '/{repair_order_id}/complete',
    summary='闭环完成',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:accept')],
)
async def complete_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderCommentActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.complete_repair_order_services(query_db, repair_order_id, payload.comment, build_operator(current_user))
    return ResponseUtil.success(msg='整修单闭环完成')


@repair_order_controller.post(
    '/{repair_order_id}/close',
    summary='关闭整修单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:repair:close')],
)
async def close_system_repair_order(
    request: Request,
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    payload: RepairOrderCloseModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await RepairOrderService.close_repair_order_services(query_db, repair_order_id, payload, build_operator(current_user))
    return ResponseUtil.success(msg='整修单已关闭')
