from datetime import datetime
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.partner_vo import PartnerModel
from module_admin.entity.vo.procure_price_vo import (
    DeleteIdsModel,
    ProcureHardwarePriceModel,
    ProcureHardwarePriceListRowModel,
    ProcurePriceApprovalActionModel,
    ProcurePriceApprovalModel,
    ProcurePriceApprovalQueryModel,
    ProcurePriceCompareRowModel,
    ProcurePriceExceptionRowModel,
    ProcurePriceNegotiationSubmitModel,
    ProcurePriceQueryModel,
    ProcureSplitRuleModel,
    ProcureSplitRuleQueryModel,
    ProcureSteelLongFeeRuleModel,
    ProcureSupplierModel,
    ProcureSupplierQueryModel,
    ProcureSteelPriceModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.procure_price_service import ProcureMasterService, ProcurePriceService
from utils.log_util import logger
from utils.response_util import ResponseUtil

procure_master_controller = APIRouterPro(
    prefix='/master',
    order_num=15,
    tags=['procure-master'],
    dependencies=[PreAuthDependency()],
)

procure_price_controller = APIRouterPro(
    prefix='/purchase',
    order_num=21,
    tags=['procure-price'],
    dependencies=[PreAuthDependency()],
)


@procure_master_controller.get(
    '/supplier/list',
    response_model=PageResponseModel[PartnerModel],
    dependencies=[UserInterfaceAuthDependency('master:supplier:list')],
)
async def list_supplier(
    request: Request,
    query: Annotated[ProcureSupplierQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcureMasterService.list_suppliers(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@procure_master_controller.get(
    '/supplier/{supplier_id}',
    response_model=DynamicResponseModel[PartnerModel],
    dependencies=[UserInterfaceAuthDependency('master:supplier:list')],
)
async def get_supplier(
    request: Request,
    supplier_id: Annotated[int, Path(description='supplier id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcureMasterService.get_supplier(query_db, supplier_id)
    return ResponseUtil.success(model_content=PartnerModel.model_validate(result) if result else None)


@procure_master_controller.post(
    '/supplier',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:supplier:add')],
)
@Log(title='Procure supplier', business_type=BusinessType.INSERT)
async def add_supplier(
    request: Request,
    model: ProcureSupplierModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.created_by = current_user.user.user_id
    model.created_at = datetime.now()
    await ProcureMasterService.add_supplier(query_db, model)
    logger.info('add supplier success')
    return ResponseUtil.success(msg='add success')


@procure_master_controller.put(
    '/supplier',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:supplier:edit')],
)
@Log(title='Procure supplier', business_type=BusinessType.UPDATE)
async def edit_supplier(
    request: Request,
    model: ProcureSupplierModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.updated_by = current_user.user.user_id
    model.updated_at = datetime.now()
    await ProcureMasterService.edit_supplier(query_db, model)
    return ResponseUtil.success(msg='edit success')


@procure_master_controller.delete(
    '/supplier/{ids}',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:supplier:remove')],
)
@Log(title='Procure supplier', business_type=BusinessType.DELETE)
async def delete_supplier(
    request: Request,
    ids: Annotated[str, Path(description='supplier ids')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProcureMasterService.delete_suppliers(query_db, DeleteIdsModel(ids=ids))
    return ResponseUtil.success(msg='delete success')


@procure_master_controller.put(
    '/supplier/{supplier_id}/toggle/{status}',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:supplier:toggle')],
)
async def toggle_supplier(
    request: Request,
    supplier_id: Annotated[int, Path(description='supplier id')],
    status: Annotated[str, Path(description='status')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await ProcureMasterService.toggle_supplier(query_db, supplier_id, status)
    return ResponseUtil.success(msg='toggle success')


@procure_master_controller.get(
    '/split-rule/list',
    response_model=PageResponseModel[ProcureSplitRuleModel],
    dependencies=[UserInterfaceAuthDependency('master:splitRule:list')],
)
async def list_split_rule(
    request: Request,
    query: Annotated[ProcureSplitRuleQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcureMasterService.list_split_rules(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@procure_master_controller.get(
    '/split-rule/{rule_id}',
    response_model=DynamicResponseModel[ProcureSplitRuleModel],
    dependencies=[UserInterfaceAuthDependency('master:splitRule:list')],
)
async def get_split_rule(
    request: Request,
    rule_id: Annotated[int, Path(description='rule id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcureMasterService.get_split_rule(query_db, rule_id)
    return ResponseUtil.success(model_content=ProcureSplitRuleModel.model_validate(result) if result else None)


@procure_master_controller.post(
    '/split-rule',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:splitRule:add')],
)
@Log(title='Procure split rule', business_type=BusinessType.INSERT)
async def add_split_rule(
    request: Request,
    model: ProcureSplitRuleModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.created_by = current_user.user.user_id
    model.created_at = datetime.now()
    await ProcureMasterService.add_split_rule(query_db, model)
    return ResponseUtil.success(msg='add success')


@procure_master_controller.put(
    '/split-rule',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:splitRule:edit')],
)
@Log(title='Procure split rule', business_type=BusinessType.UPDATE)
async def edit_split_rule(
    request: Request,
    model: ProcureSplitRuleModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.updated_by = current_user.user.user_id
    model.updated_at = datetime.now()
    await ProcureMasterService.edit_split_rule(query_db, model)
    return ResponseUtil.success(msg='edit success')


@procure_master_controller.delete(
    '/split-rule/{ids}',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:splitRule:remove')],
)
@Log(title='Procure split rule', business_type=BusinessType.DELETE)
async def delete_split_rule(
    request: Request,
    ids: Annotated[str, Path(description='rule ids')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProcureMasterService.delete_split_rules(query_db, DeleteIdsModel(ids=ids))
    return ResponseUtil.success(msg='delete success')


@procure_master_controller.put(
    '/split-rule/{rule_id}/toggle/{status}',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:splitRule:toggle')],
)
async def toggle_split_rule(
    request: Request,
    rule_id: Annotated[int, Path(description='rule id')],
    status: Annotated[str, Path(description='status')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await ProcureMasterService.toggle_split_rule(query_db, rule_id, status)
    return ResponseUtil.success(msg='toggle success')


@procure_master_controller.get(
    '/steel-price/list',
    response_model=PageResponseModel[ProcureSteelPriceModel],
    dependencies=[UserInterfaceAuthDependency('master:steelPrice:list')],
)
async def list_steel_price(
    request: Request,
    query: Annotated[ProcurePriceQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.list_steel_prices(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@procure_master_controller.get(
    '/steel-price/{price_id}',
    response_model=DynamicResponseModel[ProcureSteelPriceModel],
    dependencies=[UserInterfaceAuthDependency('master:steelPrice:list')],
)
async def get_steel_price(
    request: Request,
    price_id: Annotated[int, Path(description='price id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.get_steel_price(query_db, price_id)
    return ResponseUtil.success(model_content=ProcureSteelPriceModel.model_validate(result) if result else None)


@procure_master_controller.post(
    '/steel-price',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:steelPrice:add')],
)
@Log(title='Procure steel price', business_type=BusinessType.INSERT)
async def add_steel_price(
    request: Request,
    model: ProcureSteelPriceModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.created_by = current_user.user.user_id
    model.created_at = datetime.now()
    await ProcurePriceService.add_steel_price(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(msg='add success')


@procure_master_controller.put(
    '/steel-price',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:steelPrice:edit')],
)
@Log(title='Procure steel price', business_type=BusinessType.UPDATE)
async def edit_steel_price(
    request: Request,
    model: ProcureSteelPriceModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.updated_by = current_user.user.user_id
    model.updated_at = datetime.now()
    await ProcurePriceService.edit_steel_price(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(msg='edit success')


@procure_master_controller.delete(
    '/steel-price/{ids}',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:steelPrice:remove')],
)
@Log(title='Procure steel price', business_type=BusinessType.DELETE)
async def delete_steel_price(
    request: Request,
    ids: Annotated[str, Path(description='price ids')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProcurePriceService.delete_steel_prices(query_db, DeleteIdsModel(ids=ids), current_user.user.user_id)
    return ResponseUtil.success(msg='delete success')


@procure_master_controller.get(
    '/steel-long-fee/list',
    response_model=PageResponseModel[ProcureSteelLongFeeRuleModel],
    dependencies=[UserInterfaceAuthDependency('master:steelLongFee:list')],
)
async def list_steel_long_fee(
    request: Request,
    query: Annotated[ProcurePriceQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.list_steel_long_fee_rules(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@procure_master_controller.get(
    '/steel-long-fee/{rule_id}',
    response_model=DynamicResponseModel[ProcureSteelLongFeeRuleModel],
    dependencies=[UserInterfaceAuthDependency('master:steelLongFee:list')],
)
async def get_steel_long_fee(
    request: Request,
    rule_id: Annotated[int, Path(description='rule id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.get_steel_long_fee_rule(query_db, rule_id)
    return ResponseUtil.success(model_content=ProcureSteelLongFeeRuleModel.model_validate(result) if result else None)


@procure_master_controller.post(
    '/steel-long-fee',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:steelLongFee:add')],
)
@Log(title='Procure steel long fee', business_type=BusinessType.INSERT)
async def add_steel_long_fee(
    request: Request,
    model: ProcureSteelLongFeeRuleModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.created_by = current_user.user.user_id
    model.created_at = datetime.now()
    await ProcurePriceService.add_steel_long_fee_rule(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(msg='add success')


@procure_master_controller.put(
    '/steel-long-fee',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:steelLongFee:edit')],
)
@Log(title='Procure steel long fee', business_type=BusinessType.UPDATE)
async def edit_steel_long_fee(
    request: Request,
    model: ProcureSteelLongFeeRuleModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.updated_by = current_user.user.user_id
    model.updated_at = datetime.now()
    await ProcurePriceService.edit_steel_long_fee_rule(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(msg='edit success')


@procure_master_controller.delete(
    '/steel-long-fee/{ids}',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:steelLongFee:remove')],
)
@Log(title='Procure steel long fee', business_type=BusinessType.DELETE)
async def delete_steel_long_fee(
    request: Request,
    ids: Annotated[str, Path(description='rule ids')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProcurePriceService.delete_steel_long_fee_rules(query_db, DeleteIdsModel(ids=ids), current_user.user.user_id)
    return ResponseUtil.success(msg='delete success')


@procure_master_controller.get(
    '/hardware-price/list',
    response_model=PageResponseModel[ProcureHardwarePriceListRowModel],
    dependencies=[UserInterfaceAuthDependency('master:hardwarePrice:list')],
)
async def list_hardware_price(
    request: Request,
    query: Annotated[ProcurePriceQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.list_hardware_prices(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@procure_master_controller.get(
    '/hardware-price/{price_id}',
    response_model=DynamicResponseModel[ProcureHardwarePriceModel],
    dependencies=[UserInterfaceAuthDependency('master:hardwarePrice:list')],
)
async def get_hardware_price(
    request: Request,
    price_id: Annotated[int, Path(description='price id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.get_hardware_price(query_db, price_id)
    return ResponseUtil.success(model_content=ProcureHardwarePriceModel.model_validate(result) if result else None)


@procure_master_controller.post(
    '/hardware-price',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:hardwarePrice:add')],
)
@Log(title='Procure hardware price', business_type=BusinessType.INSERT)
async def add_hardware_price(
    request: Request,
    model: ProcureHardwarePriceModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.created_by = current_user.user.user_id
    model.created_at = datetime.now()
    await ProcurePriceService.add_hardware_price(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(msg='add success')


@procure_master_controller.put(
    '/hardware-price',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:hardwarePrice:edit')],
)
@Log(title='Procure hardware price', business_type=BusinessType.UPDATE)
async def edit_hardware_price(
    request: Request,
    model: ProcureHardwarePriceModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.updated_by = current_user.user.user_id
    model.updated_at = datetime.now()
    await ProcurePriceService.edit_hardware_price(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(msg='edit success')


@procure_master_controller.delete(
    '/hardware-price/approval-generated',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:hardwarePrice:remove')],
)
@Log(title='Clear quote generated hardware prices', business_type=BusinessType.DELETE)
async def delete_quote_generated_hardware_price(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    source_ref: Annotated[str | None, Query(alias='sourceRef', description='source ref')] = None,
) -> Response:
    result = await ProcurePriceService.delete_quote_generated_hardware_prices(
        query_db,
        source_ref=source_ref,
        user_id=current_user.user.user_id,
    )
    return ResponseUtil.success(data=result.model_dump(by_alias=True), msg='delete success')


@procure_master_controller.delete(
    '/hardware-price/{ids}',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:hardwarePrice:remove')],
)
@Log(title='Procure hardware price', business_type=BusinessType.DELETE)
async def delete_hardware_price(
    request: Request,
    ids: Annotated[str, Path(description='price ids')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProcurePriceService.delete_hardware_prices(query_db, DeleteIdsModel(ids=ids), current_user.user.user_id)
    return ResponseUtil.success(msg='delete success')


@procure_price_controller.get(
    '/price-compare/list',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:priceCompare:list')],
)
async def list_price_compare(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.list_price_compare(query_db)
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in result])


@procure_price_controller.post(
    '/price-compare/negotiated-approval',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:priceCompare:list')],
)
async def submit_price_compare_negotiated_approval(
    request: Request,
    model: ProcurePriceNegotiationSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProcurePriceService.submit_negotiated_price_approvals(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(data=result.model_dump(by_alias=True), msg='submit success')


@procure_price_controller.get(
    '/price-exception/list',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:priceException:list')],
)
async def list_price_exception(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.list_price_exceptions(query_db)
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in result])


@procure_price_controller.get(
    '/price-approval/list',
    response_model=PageResponseModel[ProcurePriceApprovalModel],
    dependencies=[UserInterfaceAuthDependency('purchase:priceApproval:list')],
)
async def list_price_approval(
    request: Request,
    query: Annotated[ProcurePriceApprovalQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.list_price_approvals(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@procure_price_controller.get(
    '/price-approval/todo/{todo_id}',
    response_model=DynamicResponseModel,
)
async def get_price_approval_todo_detail(
    request: Request,
    todo_id: Annotated[int, Path(description='todo id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProcurePriceService.get_price_approval_todo_detail(
        query_db,
        todo_id=todo_id,
        user_id=current_user.user.user_id,
        is_admin=bool(current_user.user.admin),
    )
    return ResponseUtil.success(data=result)


@procure_price_controller.post(
    '/price-approval/todo/{todo_id}/approve',
    response_model=ResponseBaseModel,
)
async def approve_price_approval_todo(
    request: Request,
    todo_id: Annotated[int, Path(description='todo id')],
    model: ProcurePriceApprovalActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProcurePriceService.approve_price_approval_todo(
        query_db,
        todo_id=todo_id,
        status='approved',
        comment=model.approval_comment,
        user_id=current_user.user.user_id,
        is_admin=bool(current_user.user.admin),
    )
    return ResponseUtil.success(data=result, msg='approve success')


@procure_price_controller.post(
    '/price-approval/todo/{todo_id}/reject',
    response_model=ResponseBaseModel,
)
async def reject_price_approval_todo(
    request: Request,
    todo_id: Annotated[int, Path(description='todo id')],
    model: ProcurePriceApprovalActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await ProcurePriceService.approve_price_approval_todo(
        query_db,
        todo_id=todo_id,
        status='rejected',
        comment=model.approval_comment,
        user_id=current_user.user.user_id,
        is_admin=bool(current_user.user.admin),
    )
    return ResponseUtil.success(data=result, msg='reject success')


@procure_price_controller.get(
    '/price-approval/{approval_id}',
    response_model=DynamicResponseModel[ProcurePriceApprovalModel],
    dependencies=[UserInterfaceAuthDependency('purchase:priceApproval:list')],
)
async def get_price_approval(
    request: Request,
    approval_id: Annotated[int, Path(description='approval id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProcurePriceService.get_price_approval(query_db, approval_id)
    return ResponseUtil.success(model_content=ProcurePriceApprovalModel.model_validate(result) if result else None)


@procure_price_controller.post(
    '/price-approval',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:priceApproval:list')],
)
async def add_price_approval(
    request: Request,
    model: ProcurePriceApprovalModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProcurePriceService.add_price_approval(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(msg='add success')


@procure_price_controller.post(
    '/price-approval/{approval_id}/approve',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:priceApproval:approve')],
)
async def approve_price_approval(
    request: Request,
    approval_id: Annotated[int, Path(description='approval id')],
    model: ProcurePriceApprovalActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProcurePriceService.set_price_approval_status(query_db, approval_id, 'approved', model.approval_comment, current_user.user.user_id)
    return ResponseUtil.success(msg='approve success')


@procure_price_controller.post(
    '/price-approval/{approval_id}/reject',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:priceApproval:reject')],
)
async def reject_price_approval(
    request: Request,
    approval_id: Annotated[int, Path(description='approval id')],
    model: ProcurePriceApprovalActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ProcurePriceService.set_price_approval_status(query_db, approval_id, 'rejected', model.approval_comment, current_user.user.user_id)
    return ResponseUtil.success(msg='reject success')
