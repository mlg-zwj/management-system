from typing import Annotated

from fastapi import Depends, File, Query, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.operation_vo import DeleteOperationModel, OperationModel, OperationPageQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.operation_service import OperationService
from utils.common_util import bytes2file_response
from utils.log_util import logger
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


@operation_controller.post(
    '/importTemplate',
    summary='获取工序价格基准导入模板接口',
    description='用于获取工序价格基准导入模板excel文件',
    response_class=StreamingResponse,
    responses={
        200: {
            'description': '流式返回工序价格基准导入模板excel文件',
            'content': {
                'application/octet-stream': {},
            },
        }
    },
    dependencies=[UserInterfaceAuthDependency('system:operation:add')],
)
async def export_operation_import_template(
    request: Request,
) -> Response:
    operation_import_template_result = await OperationService.get_operation_import_template_services()
    logger.info('获取工序价格基准导入模板成功')

    return ResponseUtil.streaming(data=bytes2file_response(operation_import_template_result))


@operation_controller.post(
    '/import',
    summary='导入工序价格基准Excel接口',
    description='用于导入工序价格/小时基准数据',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:operation:add')],
)
@Log(title='工序管理', business_type=BusinessType.IMPORT)
async def import_operation_excel(
    request: Request,
    file: UploadFile = File(..., description='Excel文件'),
    db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        result = await OperationService.import_operation_excel_services(db, file)
        logger.info(f'用户 {current_user.user.user_name} 导入工序价格基准成功')
        return ResponseUtil.success(data=result, msg='导入成功')
    except Exception as e:
        await db.rollback()
        logger.error(f'导入工序价格基准失败: {e}')
        return ResponseUtil.error(msg=f'导入失败: {str(e)}')
