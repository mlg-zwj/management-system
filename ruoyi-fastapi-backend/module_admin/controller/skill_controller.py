from typing import Annotated

from fastapi import Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from module_admin.entity.vo.user_vo import CurrentUserModel
from config.get_db import get_db
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from common.router import APIRouterPro
from common.aspect.pre_auth import CurrentUserDependency
from common.annotation.log_annotation import Log
from common.enums import BusinessType
from module_admin.entity.vo.skill_vo import SkillModel, SkillPageQueryModel, DeleteSkillModel
from module_admin.service.skill_service import SkillService
from utils.response_util import ResponseUtil
from utils.log_util import logger

skill_controller = APIRouterPro(
    prefix='/system/skill',
    order_num=18,
    tags=['主数据-技能管理'],
)


@skill_controller.get('/list', response_model=PageResponseModel[SkillModel], summary='获取技能列表')
async def list_skill(
    query: SkillPageQueryModel = Query(),
    db: AsyncSession = Depends(get_db)
):
    result = await SkillService.get_list_services(db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@skill_controller.get('/{name}', response_model=DynamicResponseModel[SkillModel], summary='获取技能详情')
async def get_skill(
    name: str,
    db: AsyncSession = Depends(get_db)
):
    result = await SkillService.get_detail_services(db, name)
    model = SkillModel.model_validate(result) if result else None
    return ResponseUtil.success(model_content=model)


@skill_controller.post('', response_model=ResponseBaseModel, summary='新增技能')
@Log(title='技能管理', business_type=BusinessType.INSERT)
async def add_skill(
    request: Request,
    model: SkillModel,
    db: AsyncSession = Depends(get_db),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None
):
    await SkillService.add_services(db, model)
    logger.info('新增技能成功')
    return ResponseUtil.success(msg='新增成功')


@skill_controller.put('', response_model=ResponseBaseModel, summary='修改技能')
@Log(title='技能管理', business_type=BusinessType.UPDATE)
async def update_skill(
    request: Request,
    model: SkillModel,
    db: AsyncSession = Depends(get_db)
):
    await SkillService.edit_services(db, model)
    logger.info('修改技能成功')
    return ResponseUtil.success(msg='修改成功')


@skill_controller.delete('/{ids}', response_model=ResponseBaseModel, summary='删除技能')
@Log(title='技能管理', business_type=BusinessType.DELETE)
async def delete_skill(
    request: Request,
    ids: str,
    db: AsyncSession = Depends(get_db)
):
    await SkillService.delete_services(db, DeleteSkillModel(ids=ids))
    logger.info('删除技能成功')
    return ResponseUtil.success(msg='删除成功')
