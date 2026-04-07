from datetime import datetime, date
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
from module_admin.entity.do.design_change_do import DesignChange
from module_admin.entity.vo.design_change_vo import (
    DesignChangeModel,
    DesignChangePageQueryModel,
    DeleteDesignChangeModel,
    DesignChangeReviewModel,
    DesignChangeConfirmModel,
)
from module_admin.entity.vo.design_change_item_vo import (
    DesignChangeItemModel,
    DesignChangeItemPageQueryModel,
    DeleteDesignChangeItemModel,
    DesignChangeItemExecuteModel,
    DesignChangeItemBatchModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.design_change_service import DesignChangeService
from module_admin.service.design_change_item_service import DesignChangeItemService
from utils.log_util import logger
from utils.response_util import ResponseUtil

design_change_controller = APIRouterPro(
    prefix='/designChange/apply', order_num=10, tags=['设变管理-设变申请'], dependencies=[PreAuthDependency()]
)


@design_change_controller.get(
    '/list',
    summary='获取设变申请分页列表接口',
    description='用于获取设变申请分页列表',
    response_model=PageResponseModel[DesignChangeModel],
    dependencies=[UserInterfaceAuthDependency('designChange:apply:list')],
)
async def get_design_change_list(
    request: Request,
    design_change_page_query: Annotated[DesignChangePageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    design_change_page_query_result = await DesignChangeService.get_design_change_list_services(
        query_db, design_change_page_query, is_page=True
    )
    logger.info('获取设变申请列表成功')
    return ResponseUtil.success(model_content=design_change_page_query_result)


@design_change_controller.post(
    '',
    summary='新增设变申请接口',
    description='用于新增设变申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:add')],
)
@Log(title='设变申请', business_type=BusinessType.INSERT)
async def add_design_change(
    request: Request,
    add_design_change: DesignChangeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_design_change.created_by = current_user.user.user_id
    add_design_change.applicant_id = current_user.user.user_id
    add_design_change.applicant_name = current_user.user.nick_name
    add_design_change.created_at = datetime.now()
    add_design_change.status = 1
    if not add_design_change.apply_date:
        add_design_change.apply_date = date.today()
    
    await DesignChangeService.add_design_change_services(query_db, add_design_change)
    logger.info('新增设变申请成功')
    return ResponseUtil.success(msg='新增成功')


@design_change_controller.put(
    '',
    summary='编辑设变申请接口',
    description='用于编辑设变申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:edit')],
)
@Log(title='设变申请', business_type=BusinessType.UPDATE)
async def edit_design_change(
    request: Request,
    edit_design_change: DesignChangeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_design_change.updated_at = datetime.now()
    edit_design_change.updated_by = current_user.user.user_id
    await DesignChangeService.edit_design_change_services(query_db, edit_design_change)
    logger.info('编辑设变申请成功')
    return ResponseUtil.success(msg='修改成功')


@design_change_controller.delete(
    '/{design_change_ids}',
    summary='删除设变申请接口',
    description='用于删除设变申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:remove')],
)
@Log(title='设变申请', business_type=BusinessType.DELETE)
async def delete_design_change(
    request: Request,
    design_change_ids: Annotated[str, Path(description='需要删除的设变申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_design_change = DeleteDesignChangeModel(ids=design_change_ids)
    await DesignChangeService.delete_design_change_services(query_db, delete_design_change)
    logger.info('删除设变申请成功')
    return ResponseUtil.success(msg='删除成功')


@design_change_controller.get(
    '/{design_change_id}',
    summary='获取设变申请详情接口',
    description='用于获取指定设变申请的详情信息',
    response_model=DynamicResponseModel[DesignChangeModel],
    dependencies=[UserInterfaceAuthDependency('designChange:apply:query')],
)
async def query_detail_design_change(
    request: Request,
    design_change_id: Annotated[int, Path(description='设变申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    detail_design_change_result = await DesignChangeService.get_design_change_detail_services(query_db, design_change_id)
    logger.info(f'获取design_change_id为{design_change_id}的信息成功')
    design_change_model = DesignChangeModel.model_validate(detail_design_change_result) if detail_design_change_result else None
    return ResponseUtil.success(model_content=design_change_model)


@design_change_controller.post(
    '/submit/{design_change_id}',
    summary='提交设变申请接口',
    description='用于提交设变申请进行评审',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:edit')],
)
@Log(title='设变申请', business_type=BusinessType.UPDATE)
async def submit_design_change(
    request: Request,
    design_change_id: Annotated[int, Path(description='设变申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await DesignChangeService.submit_design_change_services(query_db, design_change_id, current_user.user.nick_name)
    logger.info('提交设变申请成功')
    return ResponseUtil.success(msg='提交成功')


@design_change_controller.post(
    '/review',
    summary='评审设变申请接口',
    description='用于评审设变申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:review')],
)
@Log(title='设变评审', business_type=BusinessType.UPDATE)
async def review_design_change(
    request: Request,
    review: DesignChangeReviewModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await DesignChangeService.review_design_change_services(
        query_db, review, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('评审设变申请成功')
    return ResponseUtil.success(msg='评审成功')


@design_change_controller.post(
    '/confirm',
    summary='确认设变申请接口',
    description='用于确认设变申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:confirm')],
)
@Log(title='设变确认', business_type=BusinessType.UPDATE)
async def confirm_design_change(
    request: Request,
    confirm: DesignChangeConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await DesignChangeService.confirm_design_change_services(
        query_db, confirm, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('确认设变申请成功')
    return ResponseUtil.success(msg='确认成功')


@design_change_controller.get(
    '/analyze',
    summary='设变影响分析接口',
    description='分析设变影响范围，包括受影响的零件、工单等',
    response_model=DataResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('designChange:apply:query')],
)
async def analyze_design_change_impact(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    change_id: Annotated[int | None, Query(description='设计变更ID')] = None,
    mold_id: Annotated[int | None, Query(description='模具ID')] = None,
    part_id: Annotated[int | None, Query(description='零件ID')] = None,
    process_id: Annotated[int | None, Query(description='工艺ID')] = None,
    contract_id: Annotated[int | None, Query(description='合同ID')] = None
) -> Response:
    impact_result = await DesignChangeService.analyze_impact_services(
        query_db,
        change_id=change_id,
        mold_id=mold_id,
        part_id=part_id,
        process_id=process_id,
        contract_id=contract_id,
    )
    logger.info('设变影响分析完成')
    return ResponseUtil.success(data=impact_result)


@design_change_controller.get(
    '/item/list/{change_id}',
    summary='获取设变明细列表接口',
    description='用于获取指定设变申请的明细列表',
    response_model=DataResponseModel[list[DesignChangeItemModel]],
    dependencies=[UserInterfaceAuthDependency('designChange:apply:query')],
)
async def get_design_change_item_list(
    request: Request,
    change_id: Annotated[int, Path(description='设变申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    items = await DesignChangeItemService.get_design_change_items_by_change_id_services(query_db, change_id)
    logger.info(f'获取设变{change_id}的明细列表成功')
    return ResponseUtil.success(data=[DesignChangeItemModel.model_validate(item).model_dump(by_alias=True) for item in items])


@design_change_controller.post(
    '/item',
    summary='新增设变明细接口',
    description='用于新增设变明细',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:edit')],
)
@Log(title='设变明细', business_type=BusinessType.INSERT)
async def add_design_change_item(
    request: Request,
    add_item: DesignChangeItemModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_item.created_by = current_user.user.user_id
    add_item.status = 1
    await DesignChangeItemService.add_design_change_item_services(query_db, add_item)
    logger.info('新增设变明细成功')
    return ResponseUtil.success(msg='新增成功')


@design_change_controller.post(
    '/item/batch',
    summary='批量新增设变明细接口',
    description='用于批量新增设变明细',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:edit')],
)
@Log(title='设变明细', business_type=BusinessType.INSERT)
async def batch_add_design_change_item(
    request: Request,
    batch_model: DesignChangeItemBatchModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    for item in batch_model.items:
        item.created_by = current_user.user.user_id
        item.status = 1
    await DesignChangeItemService.batch_add_design_change_item_services(query_db, batch_model)
    logger.info('批量新增设变明细成功')
    return ResponseUtil.success(msg='新增成功')


@design_change_controller.put(
    '/item',
    summary='编辑设变明细接口',
    description='用于编辑设变明细',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:edit')],
)
@Log(title='设变明细', business_type=BusinessType.UPDATE)
async def edit_design_change_item(
    request: Request,
    edit_item: DesignChangeItemModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_item.updated_by = current_user.user.user_id
    await DesignChangeItemService.edit_design_change_item_services(query_db, edit_item)
    logger.info('编辑设变明细成功')
    return ResponseUtil.success(msg='修改成功')


@design_change_controller.delete(
    '/item/{item_ids}',
    summary='删除设变明细接口',
    description='用于删除设变明细',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:edit')],
)
@Log(title='设变明细', business_type=BusinessType.DELETE)
async def delete_design_change_item(
    request: Request,
    item_ids: Annotated[str, Path(description='需要删除的设变明细ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_item = DeleteDesignChangeItemModel(ids=item_ids)
    await DesignChangeItemService.delete_design_change_item_services(query_db, delete_item)
    logger.info('删除设变明细成功')
    return ResponseUtil.success(msg='删除成功')


@design_change_controller.post(
    '/item/execute',
    summary='执行设变明细接口',
    description='用于开始执行或完成设变明细',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('designChange:apply:execute')],
)
@Log(title='设变执行', business_type=BusinessType.UPDATE)
async def execute_design_change_item(
    request: Request,
    execute_model: DesignChangeItemExecuteModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await DesignChangeItemService.execute_design_change_item_services(
        query_db, execute_model, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('执行设变明细成功')
    return ResponseUtil.success(msg='操作成功')
