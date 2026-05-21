from datetime import datetime
from typing import Annotated

from fastapi import File, Form, Path, Query, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.bom_vo import BomModel, BomPageQueryModel, BomReportQueryModel, DeleteBomModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.bom_service import BomService
from utils.common_util import bytes2file_response
from utils.log_util import logger
from utils.response_util import ResponseUtil

bom_controller = APIRouterPro(
    prefix='/system/bom',
    order_num=15,
    tags=['系统管理-BOM管理'],
    dependencies=[PreAuthDependency()],
)


@bom_controller.get(
    '/list',
    summary='获取 BOM 分页列表',
    description='用于获取 BOM 分页列表',
    response_model=PageResponseModel[BomModel],
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_system_bom_list(
    request: Request,
    bom_page_query: Annotated[BomPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    bom_page_query_result = await BomService.get_bom_list_services(query_db, bom_page_query, is_page=True)
    logger.info('获取 BOM 列表成功')
    return ResponseUtil.success(model_content=bom_page_query_result)


@bom_controller.get(
    '/report/mold-summary',
    summary='获取 BOM 按模具汇总报表',
    description='按模具和物料汇总 BOM 需求、库存、缺料与采购状态',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_bom_mold_summary_report(
    request: Request,
    report_query: Annotated[BomReportQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await BomService.get_bom_mold_summary_report_services(query_db, report_query)
    logger.info('获取 BOM 模具汇总报表成功')
    return ResponseUtil.success(data=rows)


@bom_controller.get(
    '/report/material-summary',
    summary='获取 BOM 按物料汇总报表',
    description='按物料汇总跨模具需求、库存、缺料与采购状态',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_bom_material_summary_report(
    request: Request,
    report_query: Annotated[BomReportQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await BomService.get_bom_material_summary_report_services(query_db, report_query)
    logger.info('获取 BOM 物料汇总报表成功')
    return ResponseUtil.success(data=rows)


@bom_controller.get(
    '/report/purchase-progress',
    summary='获取 BOM 采购进度报表',
    description='按 BOM 跟踪请购、下单、到货与未满足数量',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_bom_purchase_progress_report(
    request: Request,
    report_query: Annotated[BomReportQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await BomService.get_bom_purchase_progress_report_services(query_db, report_query)
    logger.info('获取 BOM 采购进度报表成功')
    return ResponseUtil.success(data=rows)


@bom_controller.get(
    '/report/pending-purchase',
    summary='获取 BOM 待采购报表',
    description='筛选缺料且尚未完成采购闭环的 BOM 项目',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_bom_pending_purchase_report(
    request: Request,
    report_query: Annotated[BomReportQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await BomService.get_bom_pending_purchase_report_services(query_db, report_query)
    logger.info('获取 BOM 待采购报表成功')
    return ResponseUtil.success(data=rows)


@bom_controller.post(
    '/exportByMold',
    summary='按模具导出 BOM 工艺清单',
    description='用于按模具生成 BOM 工艺清单 Excel',
    response_class=StreamingResponse,
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
@Log(title='BOM 工艺清单', business_type=BusinessType.EXPORT)
async def export_bom_by_mold(
    request: Request,
    mold_id: Annotated[int, Form(alias='moldId', description='模具 ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    export_result = await BomService.export_bom_by_mold_services(query_db, mold_id)
    logger.info(f'按模具导出 BOM 工艺清单成功，mold_id={mold_id}')
    return ResponseUtil.streaming(data=bytes2file_response(export_result))


@bom_controller.post(
    '/importByMold',
    summary='按模具导入 BOM 工艺清单',
    description='用于按模具导入 BOM 工艺清单 Excel',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:add')],
)
@Log(title='BOM 工艺清单', business_type=BusinessType.IMPORT)
async def import_bom_by_mold(
    request: Request,
    mold_id: Annotated[int, Form(alias='moldId', description='模具 ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    file: UploadFile = File(..., description='Excel 文件'),
) -> Response:
    content = await file.read()
    result = await BomService.import_bom_by_mold_services(
        query_db,
        mold_id,
        content,
        current_user.user.user_id if current_user and current_user.user else None,
    )
    logger.info(f'按模具导入 BOM 工艺清单成功，mold_id={mold_id}, result={result}')
    return ResponseUtil.success(data=result, msg=f"导入成功：新增{result.get('created', 0)}条，更新{result.get('updated', 0)}条")


@bom_controller.post(
    '',
    summary='新增 BOM',
    description='用于新增 BOM',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:add')],
)
@Log(title='BOM 管理', business_type=BusinessType.INSERT)
async def add_system_bom(
    request: Request,
    add_bom: BomModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_bom.created_by = current_user.user.user_id
    add_bom.created_at = datetime.now()
    await BomService.add_bom_services(query_db, add_bom)
    logger.info('新增 BOM 成功')
    return ResponseUtil.success(msg='新增成功')


@bom_controller.put(
    '',
    summary='编辑 BOM',
    description='用于编辑 BOM',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:edit')],
)
@Log(title='BOM 管理', business_type=BusinessType.UPDATE)
async def edit_system_bom(
    request: Request,
    edit_bom: BomModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_bom.updated_at = datetime.now()
    edit_bom.updated_by = current_user.user.user_id
    await BomService.edit_bom_services(query_db, edit_bom)
    logger.info('编辑 BOM 成功')
    return ResponseUtil.success(msg='修改成功')


@bom_controller.delete(
    '/{bom_ids}',
    summary='删除 BOM',
    description='用于删除 BOM',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:remove')],
)
@Log(title='BOM 管理', business_type=BusinessType.DELETE)
async def delete_system_bom(
    request: Request,
    bom_ids: Annotated[str, Path(description='需要删除的 BOM ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_bom = DeleteBomModel(ids=bom_ids)
    await BomService.delete_bom_services(query_db, delete_bom)
    logger.info('删除 BOM 成功')
    return ResponseUtil.success(msg='删除成功')


@bom_controller.get(
    '/shortage/{mold_id}',
    summary='获取模具 BOM 缺料信息',
    description='用于获取指定模具的 BOM 缺料信息',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_bom_shortage_by_mold(
    request: Request,
    mold_id: Annotated[int, Path(description='模具 ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    part_id: Annotated[int | None, Query(alias='partId', description='零件 ID')] = None,
) -> Response:
    bom_list = await BomService.get_bom_shortage_by_mold_services(query_db, mold_id, part_id=part_id)
    logger.info(f'获取模具 {mold_id} 的 BOM 缺料信息成功 part_id={part_id}')
    return ResponseUtil.success(data=bom_list)


@bom_controller.get(
    '/{bom_id}',
    summary='获取 BOM 详情',
    description='用于获取指定 BOM 的详情信息',
    response_model=DynamicResponseModel[BomModel],
    dependencies=[UserInterfaceAuthDependency('system:bom:query')],
)
async def query_detail_system_bom(
    request: Request,
    bom_id: Annotated[int, Path(description='BOM ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_bom_result = await BomService.get_bom_detail_services(query_db, bom_id)
    logger.info(f'获取 BOM 详情成功，bom_id={bom_id}')
    bom_model = BomModel.model_validate(detail_bom_result) if detail_bom_result else None
    return ResponseUtil.success(model_content=bom_model)
