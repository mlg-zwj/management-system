from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.design_density_vo import DesignDensityModel, DesignDensityQueryModel, DesignDensitySaveModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.design_density_service import DesignDensityService
from utils.log_util import logger
from utils.response_util import ResponseUtil

design_density_controller = APIRouterPro(
    prefix="/design/density",
    order_num=23,
    tags=["设计管理-材质密度"],
    dependencies=[PreAuthDependency()],
)


@design_density_controller.get(
    "/list",
    summary="获取材质密度列表",
    response_model=PageResponseModel[DesignDensityModel],
    dependencies=[UserInterfaceAuthDependency("design:density:list")],
)
async def get_design_density_list(
    request: Request,
    query_object: Annotated[DesignDensityQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await DesignDensityService.get_list_services(query_db, query_object, is_page=True)
    logger.info("获取材质密度列表成功")
    return ResponseUtil.success(model_content=result)


@design_density_controller.get(
    "/{density_id}",
    summary="获取材质密度详情",
    response_model=DynamicResponseModel[DesignDensityModel],
    dependencies=[UserInterfaceAuthDependency("design:density:list")],
)
async def get_design_density_detail(
    request: Request,
    density_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await DesignDensityService.get_detail_services(query_db, density_id)
    model = DesignDensityModel.model_validate(result) if result else None
    logger.info("获取材质密度详情成功")
    return ResponseUtil.success(model_content=model)


@design_density_controller.post(
    "",
    summary="新增材质密度",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("design:density:add")],
)
@Log(title="材质密度", business_type=BusinessType.INSERT)
async def add_design_density(
    request: Request,
    model: DesignDensitySaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await DesignDensityService.add_services(query_db, model, current_user.user.user_id)
    logger.info("新增材质密度成功")
    return ResponseUtil.success(msg="新增成功")


@design_density_controller.put(
    "/{density_id}",
    summary="修改材质密度",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("design:density:edit")],
)
@Log(title="材质密度", business_type=BusinessType.UPDATE)
async def update_design_density(
    request: Request,
    density_id: int,
    model: DesignDensitySaveModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await DesignDensityService.edit_services(query_db, density_id, model, current_user.user.user_id)
    logger.info("修改材质密度成功")
    return ResponseUtil.success(msg="修改成功")


@design_density_controller.delete(
    "/{density_id}",
    summary="删除材质密度",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("design:density:remove")],
)
@Log(title="材质密度", business_type=BusinessType.DELETE)
async def delete_design_density(
    request: Request,
    density_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await DesignDensityService.delete_services(query_db, density_id)
    logger.info("删除材质密度成功")
    return ResponseUtil.success(msg="删除成功")
