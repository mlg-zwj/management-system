import mimetypes
from typing import Annotated

from fastapi import File, Form, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DynamicResponseModel
from exceptions.exception import ServiceException
from module_admin.entity.vo.design_upload_vo import (
    DesignUploadChangeSubmitRequestModel,
    DesignUploadConfirmImportRequestModel,
    DesignMoldRepairResultModel,
    DesignUploadParseResultModel,
    DesignUploadValidateRequestModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.design_change_submit_service import DesignChangeSubmitService
from module_admin.service.design_mold_repair_service import DesignMoldRepairService
from module_admin.service.design_upload_import_service import DesignUploadImportService
from module_admin.service.design_upload_parse_service import DesignUploadParseService
from module_admin.service.design_upload_validation_service import DesignUploadValidationService
from module_admin.service.hardware_drawing_service import HardwareDrawingService
from utils.log_util import logger
from utils.response_util import ResponseUtil

design_upload_controller = APIRouterPro(
    prefix="/design/upload",
    order_num=21,
    tags=["设计管理-设计上传"],
    dependencies=[PreAuthDependency()],
)

DRAWING_PREVIEW_PERMISSIONS = [
    "design:upload:parse",
    "purchase:workbench:list",
    "purchase:order:list",
]


@design_upload_controller.post(
    "/parse",
    summary="解析设计上传文件",
    response_model=DynamicResponseModel[DesignUploadParseResultModel],
    dependencies=[UserInterfaceAuthDependency("design:upload:parse")],
)
async def parse_design_upload_file(
    request: Request,
    file: Annotated[UploadFile, File(...)],
    sheet_type: Annotated[str, Form(alias="sheetType")],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    design_order_type: Annotated[str, Form(alias="designOrderType")] = "new_model",
    design_order_sub_type: Annotated[str | None, Form(alias="designOrderSubType")] = None,
) -> Response:
    result = await DesignUploadParseService.parse_upload_services(
        query_db,
        file,
        sheet_type,
        current_user.user.user_id,
        design_order_type,
        design_order_sub_type,
    )
    logger.info("解析设计上传文件成功")
    return ResponseUtil.success(data=result)


@design_upload_controller.get(
    "/standard-drawing-preview",
    summary="预览厂内标准件图纸",
    dependencies=[UserInterfaceAuthDependency(DRAWING_PREVIEW_PERMISSIONS)],
)
async def preview_standard_hardware_drawing(
    request: Request,
    file_name: Annotated[str, Query(alias="fileName")],
) -> FileResponse:
    file_path = DesignUploadParseService.resolve_standard_hardware_drawing_file(file_name)
    if file_path is None:
        raise ServiceException(message="厂内标准件图纸不存在")
    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type=mimetypes.guess_type(file_path.name)[0] or "application/octet-stream",
    )


@design_upload_controller.get(
    "/misumi-drawing-preview",
    summary="预览米思米图纸",
    dependencies=[UserInterfaceAuthDependency(DRAWING_PREVIEW_PERMISSIONS)],
)
async def preview_misumi_hardware_drawing(
    request: Request,
    category: Annotated[str, Query()],
    file_name: Annotated[str, Query(alias="fileName")],
) -> FileResponse:
    file_path = HardwareDrawingService.resolve_misumi_drawing_file(category, file_name)
    if file_path is None:
        raise ServiceException(message="米思米图纸不存在")
    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type="application/pdf",
    )


@design_upload_controller.post(
    "/ai-check",
    summary="校验设计上传明细",
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency("design:upload:parse")],
)
async def validate_design_upload_card(request: Request, body: DesignUploadValidateRequestModel) -> Response:
    result = DesignUploadValidationService.validate_preview_rows(body.preview_rows, body.mold_code, body.sheet_type)
    logger.info("设计上传明细校验完成")
    return ResponseUtil.success(data=result)


@design_upload_controller.post(
    "/confirm-import",
    summary="确认导入设计上传结果",
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency("design:upload:import")],
)
async def confirm_design_upload_import(
    request: Request,
    body: DesignUploadConfirmImportRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignUploadImportService.confirm_import_services(
        query_db,
        body.session_id,
        body.mold_code,
        body.sheet_type,
        body.preview_rows,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
        body.design_order_type,
        body.design_order_sub_type,
        body.urgency_level,
        body.expected_date,
        body.import_mode,
        body.has_existing_purchase_context,
        body.approver_overrides,
    )
    logger.info("设计上传确认导入成功")
    return ResponseUtil.success(data=result)


@design_upload_controller.post(
    "/change-submit",
    summary="提交设计变更请购",
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency("design:upload:change")],
)
async def submit_design_upload_change(
    request: Request,
    body: DesignUploadChangeSubmitRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignChangeSubmitService.submit_change_services(
        query_db,
        body.session_id,
        body.mold_code,
        body.sheet_type,
        body.change_type,
        body.change_sub_type,
        body.reason,
        body.urgency,
        body.preview_rows,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info("设计上传变更提交成功")
    return ResponseUtil.success(data=result)


@design_upload_controller.post(
    "/mold-repair",
    summary="上传修模改模图纸并自动上报异常",
    response_model=DynamicResponseModel[DesignMoldRepairResultModel],
    dependencies=[UserInterfaceAuthDependency("design:upload:parse")],
)
async def upload_mold_repair_drawing(
    request: Request,
    file: Annotated[UploadFile, File(...)],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    skip_vision: Annotated[bool, Form(alias="skipVision")] = False,
) -> Response:
    result = await DesignMoldRepairService.process_mold_repair_upload_services(
        query_db,
        file,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
        skip_vision=skip_vision,
    )
    logger.info("修模改模图纸处理成功")
    return ResponseUtil.success(data=result)
