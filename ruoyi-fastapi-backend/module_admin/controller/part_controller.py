from datetime import datetime
from pathlib import Path as FilePath
from typing import Annotated

from fastapi import File, Form, Path, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.constant import with_exception_form_read_perms
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel, ResultModel
from module_admin.entity.vo.part_vo import (
    DeletePartModel,
    PartModel,
    PartMoldExportModel,
    PartOutsourceBatchLaunchModel,
    PartPageQueryModel,
)
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.part_service import PartService
from utils.common_util import bytes2file_response
from utils.log_util import logger
from utils.response_util import ResponseUtil


def resolve_part_nc_attachment_path(attachments: list[dict], file_name: str) -> FilePath | None:
    normalized_name = FilePath(file_name or '').name
    if not normalized_name:
        return None
    for item in attachments:
        item_name = FilePath(str(item.get('fileName') or item.get('name') or '')).name
        source_name = FilePath(str(item.get('sourceFileName') or '')).name
        item_path = FilePath(str(item.get('filePath') or ''))
        if normalized_name in {item_name, source_name} and item_path.exists() and item_path.is_file():
            return item_path
    return None


def resolve_part_nc_attachment_download_name(attachments: list[dict], file_name: str, local_path: FilePath) -> str:
    normalized_name = FilePath(file_name or '').name
    for item in attachments:
        item_name = FilePath(str(item.get('fileName') or item.get('name') or '')).name
        source_name = FilePath(str(item.get('sourceFileName') or '')).name
        if normalized_name in {item_name, source_name}:
            return item_name or local_path.name
    return local_path.name

part_controller = APIRouterPro(
    prefix='/system/part',
    order_num=12,
    tags=['系统管理-零件管理'],
    dependencies=[PreAuthDependency()],
)


@part_controller.get(
    '/list',
    summary='分页查询零件列表',
    description='分页查询零件数据',
    response_model=PageResponseModel[PartModel],
    dependencies=[UserInterfaceAuthDependency(with_exception_form_read_perms('system:part:list'))],
)
async def get_system_part_list(
    request: Request,
    part_page_query: Annotated[PartPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartService.get_part_list_services(query_db, part_page_query, is_page=True)
    logger.info('分页查询零件列表成功')
    return ResponseUtil.success(model_content=result)


@part_controller.post(
    '/exportByMold',
    summary='按模具导出零件列表',
    description='用于按模具导出零件 Excel',
    response_class=StreamingResponse,
    dependencies=[UserInterfaceAuthDependency('system:part:list')],
)
@Log(title='零件管理', business_type=BusinessType.EXPORT)
async def export_part_by_mold(
    request: Request,
    part_export_query: Annotated[PartMoldExportModel, Form()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    export_result = await PartService.export_parts_by_mold_services(query_db, part_export_query.mold_id)
    logger.info(f'按模具导出零件成功 mold_id={part_export_query.mold_id}')
    return ResponseUtil.streaming(data=bytes2file_response(export_result))


@part_controller.post(
    '',
    summary='新增零件',
    description='新增零件信息',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:add')],
)
@Log(title='零件管理', business_type=BusinessType.INSERT)
async def add_system_part(
    request: Request,
    add_part: PartModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_part.created_by = current_user.user.user_id
    add_part.created_at = datetime.now()
    await PartService.add_part_services(query_db, add_part)
    logger.info('新增零件成功')
    return ResponseUtil.success(msg='新增成功')


@part_controller.put(
    '',
    summary='修改零件',
    description='修改零件信息',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:edit')],
)
@Log(title='零件管理', business_type=BusinessType.UPDATE)
async def edit_system_part(
    request: Request,
    edit_part: PartModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_part.updated_at = datetime.now()
    edit_part.updated_by = current_user.user.user_id
    await PartService.edit_part_services(query_db, edit_part)
    logger.info('修改零件成功')
    return ResponseUtil.success(msg='修改成功')


@part_controller.delete(
    '/{part_ids}',
    summary='删除零件',
    description='根据 ID 删除零件',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:remove')],
)
@Log(title='零件管理', business_type=BusinessType.DELETE)
async def delete_system_part(
    request: Request,
    part_ids: Annotated[str, Path(description='多个零件 ID，使用逗号分隔')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    delete_part = DeletePartModel(ids=part_ids)
    await PartService.delete_part_services(query_db, delete_part)
    logger.info('删除零件成功')
    return ResponseUtil.success(msg='删除成功')


@part_controller.post(
    '/{part_id}/launch-part-outsource',
    summary='发起零件委外接口',
    response_model=DataResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('system:part:edit')],
)
@Log(title='零件管理', business_type=BusinessType.UPDATE)
async def launch_system_part_outsource(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await PartService.launch_part_outsource_project_services(
            query_db,
            part_id,
            current_user.user.user_id,
        )
        msg = '已发起零件委外' if result.get('created') else '已存在零件委外项目'
        logger.info(f'用户 {current_user.user.user_name} 发起零件委外成功 part_id={part_id}')
        return ResponseUtil.success(data=result, msg=msg)
    except Exception as e:
        await query_db.rollback()
        logger.error(f'发起零件委外失败 part_id={part_id}: {e}')
        return ResponseUtil.error(msg=f'发起零件委外失败: {str(e)}')


@part_controller.post(
    '/batch-launch-part-outsource',
    summary='批量发起零件委外接口',
    response_model=DataResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('system:part:edit')],
)
@Log(title='零件管理', business_type=BusinessType.UPDATE)
async def batch_launch_system_part_outsource(
    request: Request,
    batch_request: PartOutsourceBatchLaunchModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await PartService.batch_launch_part_outsource_project_services(
            query_db,
            batch_request,
            current_user.user.user_id,
        )
        failed_count = int(result.get('failedCount') or 0)
        success_count = int(result.get('successCount') or 0)
        msg = (
            f'已发送委外 {success_count} 条，失败 {failed_count} 条'
            if failed_count
            else f'已发送委外 {success_count} 条'
        )
        logger.info(
            f'用户 {current_user.user.user_name} 批量发起零件委外完成 '
            f'success={success_count} failed={failed_count}'
        )
        return ResponseUtil.success(data=result, msg=msg)
    except Exception as e:
        await query_db.rollback()
        logger.error(f'批量发起零件委外失败: {e}')
        return ResponseUtil.error(msg=f'批量发起零件委外失败: {str(e)}')


@part_controller.get(
    '/{part_id}',
    summary='查询零件详情',
    description='根据零件 ID 查询零件详情',
    response_model=DynamicResponseModel[PartModel],
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def query_detail_system_part(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_part_result = await PartService.get_part_detail_services(query_db, part_id)
    logger.info(f'查询零件详情成功 part_id={part_id}')
    part_model = PartModel.model_validate(detail_part_result) if detail_part_result else None
    return ResponseUtil.success(model_content=part_model)


@part_controller.post(
    '/{part_id}/recheck',
    summary='重校验零件接口',
    description='根据零件最近导入工作区重跑该零件 JSON 解析',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:edit')],
)
@Log(title='零件管理', business_type=BusinessType.UPDATE)
async def recheck_system_part(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    try:
        result = await PartService.recheck_part_services(query_db, part_id, current_user.user.user_id)
        logger.info(f'重校验零件成功 part_id={part_id}')
        return ResponseUtil.success(data=result, msg='零件重校验完成')
    except Exception as e:
        await query_db.rollback()
        logger.error(f'重校验零件失败 part_id={part_id}: {e}')
        return ResponseUtil.error(msg=f'零件重校验失败: {str(e)}')


@part_controller.get(
    '/{part_id}/operations',
    summary='查询零件工艺工序',
    description='根据零件 ID 查询对应工艺路线下的工序列表',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def query_part_process_operations(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    operations = await PartService.get_part_process_operations_services(query_db, part_id)
    logger.info(f'查询零件工序成功 part_id={part_id}')
    operation_models = [ProcessOperationModel.model_validate(item) for item in operations]
    return ResultModel.ok(operation_models)


@part_controller.get(
    '/{part_id}/nc-program-attachments',
    summary='查询零件NC程序附件',
    description='根据零件 ID 查询 ZIP 导入工作区中匹配到的 NC 加工程序单附件',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def query_part_nc_program_attachments(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    attachments = await PartService.get_part_nc_program_attachments_services(query_db, part_id)
    logger.info(f'查询零件NC程序附件成功 part_id={part_id}')
    return ResultModel.ok(attachments)


@part_controller.get(
    '/{part_id}/nc-program-attachments/download',
    summary='下载零件NC程序附件',
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def download_part_nc_program_attachment(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    file_name: Annotated[str, Query(alias='fileName', description='附件文件名')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> FileResponse:
    attachments = await PartService.get_part_nc_program_attachments_services(query_db, part_id)
    local_path = resolve_part_nc_attachment_path(attachments, file_name)
    if local_path is None:
        raise FileNotFoundError('NC程序附件不存在或不属于当前零件')
    download_name = resolve_part_nc_attachment_download_name(attachments, file_name, local_path)
    return FileResponse(
        path=local_path,
        filename=download_name,
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


@part_controller.get(
    '/{part_id}/nc-program-attachments/preview',
    summary='预览零件NC程序附件',
    dependencies=[UserInterfaceAuthDependency('system:part:query')],
)
async def preview_part_nc_program_attachment(
    request: Request,
    part_id: Annotated[int, Path(description='零件ID')],
    file_name: Annotated[str, Query(alias='fileName', description='附件文件名')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    attachments = await PartService.get_part_nc_program_attachments_services(query_db, part_id)
    local_path = resolve_part_nc_attachment_path(attachments, file_name)
    if local_path is None:
        raise FileNotFoundError('NC程序附件不存在或不属于当前零件')
    preview_data = PartService.build_nc_program_attachment_preview(local_path)
    return ResultModel.ok(preview_data)


@part_controller.post(
    '/import',
    summary='导入零件 Excel 接口',
    description='用于导入零件报价单 Excel 数据',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:add')],
)
@Log(title='零件管理', business_type=BusinessType.IMPORT)
async def import_system_part_excel(
    request: Request,
    mold_id: Annotated[int, Form(description='模具ID')],
    file: UploadFile = File(..., description='Excel文件'),
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        result = await PartService.import_part_excel_services(query_db, file, mold_id, current_user.user.user_id)
        logger.info(f'用户 {current_user.user.user_name} 导入零件 Excel 成功')
        return ResponseUtil.success(data=result, msg='导入成功')
    except Exception as e:
        await query_db.rollback()
        logger.error(f'导入零件 Excel 失败: {e}')
        return ResponseUtil.error(msg=f'导入失败: {str(e)}')


@part_controller.post(
    '/import-json',
    summary='导入零件 JSON 接口',
    description='用于根据 JSON 文件名和 processing 自动导入零件并绑定模具与工艺路线',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:part:add')],
)
@Log(title='零件管理', business_type=BusinessType.IMPORT)
async def import_system_part_json(
    request: Request,
    file: UploadFile = File(..., description='JSON文件'),
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        result = await PartService.import_part_json_services(query_db, file, current_user.user.user_id)
        logger.info(f'用户 {current_user.user.user_name} 导入零件 JSON 成功')
        return ResponseUtil.success(data=result, msg='导入成功')
    except Exception as e:
        await query_db.rollback()
        logger.error(f'导入零件 JSON 失败: {e}')
        return ResponseUtil.error(msg=f'导入失败: {str(e)}')
