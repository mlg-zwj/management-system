from pathlib import Path as FilePath
from typing import Annotated

from fastapi import Path, Query, Request, Response
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.router import APIRouterPro
from common.vo import ResultModel
from module_admin.controller.part_controller import (
    resolve_part_nc_attachment_download_name,
    resolve_part_nc_attachment_path,
)
from module_admin.dao.repair_order_dao import RepairOrderDao
from module_admin.dao.warehouse_dao import WarehouseDao
from module_admin.entity.vo.warehouse_vo import WarehousePageQueryModel
from module_admin.service.part_service import PartService
from module_admin.service.repair_order_service import RepairOrderService
from module_admin.service.work_order_service import WorkOrderService
from utils.log_util import logger


work_order_scan_controller = APIRouterPro(
    prefix='/scan/work-order',
    order_num=31,
    tags=['生产管理-工单扫码'],
)


def resolve_scan_frontend_base_url(request: Request) -> str:
    origin = str(request.headers.get('origin') or '').strip().rstrip('/')
    if origin:
        return origin
    referer = str(request.headers.get('referer') or '').strip()
    if referer:
        return referer.split('/#/', 1)[0].split('/scan/', 1)[0].rstrip('/')
    return str(request.base_url).rstrip('/')


def build_scan_warehouse_option(item: dict | object) -> dict:
    if isinstance(item, dict):
        return {
            'id': item.get('id'),
            'warehouseNo': item.get('warehouseNo') or item.get('warehouse_no'),
            'warehouseName': item.get('warehouseName') or item.get('warehouse_name'),
            'warehouseType': item.get('warehouseType') or item.get('warehouse_type'),
            'warehouseKind': item.get('warehouseKind') or item.get('warehouse_kind'),
            'businessScope': item.get('businessScope') or item.get('business_scope'),
            'defaultInventoryType': item.get('defaultInventoryType') or item.get('default_inventory_type'),
        }

    return {
        'id': item.id,
        'warehouseNo': item.warehouse_no,
        'warehouseName': item.warehouse_name,
        'warehouseType': item.warehouse_type,
        'warehouseKind': item.warehouse_kind,
        'businessScope': item.business_scope,
        'defaultInventoryType': item.default_inventory_type,
    }


@work_order_scan_controller.get(
    '/{work_order_id}/detail',
    summary='获取扫码工单详情',
    description='用于电子工单二维码扫码后查看工单只读摘要、工序、用料、排产与 NC 程序单附件',
    response_model=ResultModel,
)
async def get_scan_work_order_detail(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await WorkOrderService.get_work_order_scan_detail_services(
        query_db,
        work_order_id,
        base_url=resolve_scan_frontend_base_url(request),
    )
    logger.info(f'获取扫码工单详情成功 work_order_id={work_order_id}')
    return ResultModel.ok(result)


@work_order_scan_controller.get(
    '/warehouses/finished',
    summary='获取扫码成品库选项',
    description='用于二维码工作台最终质检合格后选择成品入库仓库',
    response_model=ResultModel,
)
async def get_scan_finished_warehouses(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    rows = await WarehouseDao.get_list(
        query_db,
        WarehousePageQueryModel(
            pageNum=1,
            pageSize=200,
            warehouseKind='physical',
            businessScope='part',
            defaultInventoryType='finished',
            status=1,
        ),
        is_page=False,
    )
    result = [build_scan_warehouse_option(item) for item in rows]
    return ResultModel.ok(result)


@work_order_scan_controller.get(
    '/{work_order_id}/repair/{repair_order_id}/flow',
    summary='获取扫码工单关联整修单流程',
    description='用于二维码工作台查看当前工单已关联整修单的只读流程进度',
    response_model=ResultModel,
)
async def get_scan_work_order_repair_flow(
    work_order_id: Annotated[int, Path(description='工单ID')],
    repair_order_id: Annotated[int, Path(description='整修单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    scan_detail = await WorkOrderService.get_work_order_scan_detail_services(query_db, work_order_id)
    work_order = (scan_detail or {}).get('workOrder') or {}
    linked_repair_order_id = WorkOrderService._parse_int(work_order.get('repairOrderId'))
    repair_order = await RepairOrderDao.get_repair_order_by_id(query_db, repair_order_id)
    if not repair_order:
        raise FileNotFoundError('整修单不存在')

    repair_source_type = getattr(repair_order, 'source_type', None)
    repair_source_id = WorkOrderService._parse_int(getattr(repair_order, 'source_id', None))
    linked_by_work_order = linked_repair_order_id == repair_order_id
    linked_by_repair_source = repair_source_type == 'work_order' and repair_source_id == work_order_id
    if not linked_by_work_order and not linked_by_repair_source:
        logger.warning(
            'scan work order repair link mismatch '
            f'work_order_id={work_order_id}, repair_order_id={repair_order_id}, '
            f'work_order_repair_order_id={linked_repair_order_id}, '
            f'repair_source_type={repair_source_type}, repair_source_id={repair_source_id}'
        )
        raise FileNotFoundError('当前工单未关联该整修单')
    if linked_by_repair_source and not linked_by_work_order:
        logger.warning(
            'scan work order repair link is out of sync '
            f'work_order_id={work_order_id}, repair_order_id={repair_order_id}, '
            f'work_order_repair_order_id={linked_repair_order_id}'
        )
    detail = await RepairOrderService.get_repair_order_flow_detail_services(query_db, repair_order_id)
    logger.info(f'获取扫码工单关联整修单流程成功 work_order_id={work_order_id}, repair_order_id={repair_order_id}')
    return ResultModel.ok(detail)


@work_order_scan_controller.get(
    '/{work_order_id}/nc-program-attachments/download',
    summary='扫码下载工单 NC 程序附件',
)
async def download_scan_work_order_nc_program_attachment(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    file_name: Annotated[str, Query(alias='fileName', description='附件文件名')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> FileResponse:
    scan_detail = await WorkOrderService.get_work_order_scan_detail_services(query_db, work_order_id)
    work_order = (scan_detail or {}).get('workOrder') or {}
    part_id = WorkOrderService._parse_int(work_order.get('partId'))
    if part_id is None:
        raise FileNotFoundError('工单未关联零件')
    attachments = await PartService.get_part_nc_program_attachments_services(query_db, part_id)
    local_path = resolve_part_nc_attachment_path(attachments, file_name)
    if local_path is None:
        raise FileNotFoundError('NC程序附件不存在或不属于当前工单')
    download_name = resolve_part_nc_attachment_download_name(attachments, file_name, local_path)
    return FileResponse(
        path=local_path,
        filename=download_name,
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


@work_order_scan_controller.get(
    '/{work_order_id}/nc-program-attachments/preview',
    summary='扫码预览工单 NC 程序附件',
    response_model=ResultModel,
)
async def preview_scan_work_order_nc_program_attachment(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    file_name: Annotated[str, Query(alias='fileName', description='附件文件名')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    scan_detail = await WorkOrderService.get_work_order_scan_detail_services(query_db, work_order_id)
    work_order = (scan_detail or {}).get('workOrder') or {}
    part_id = WorkOrderService._parse_int(work_order.get('partId'))
    if part_id is None:
        raise FileNotFoundError('工单未关联零件')
    attachments = await PartService.get_part_nc_program_attachments_services(query_db, part_id)
    local_path: FilePath | None = resolve_part_nc_attachment_path(attachments, file_name)
    if local_path is None:
        raise FileNotFoundError('NC程序附件不存在或不属于当前工单')
    preview_data = PartService.build_nc_program_attachment_preview(local_path)
    return ResultModel.ok(preview_data)
