"""
委外工单履约 — 收货/发货/看板 Controller
"""
from datetime import datetime
from typing import Annotated, Optional

from fastapi import Path, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
from module_entrust.service.order_fulfillment_constants import ORDER_STAGES
from utils.response_util import ResponseUtil

order_fulfillment_controller = APIRouterPro(
    prefix='/entrust/fulfillment',
    order_num=13,
    tags=['委外管理-工单履约'],
    dependencies=[PreAuthDependency()],
)


class MaterialShipmentLineIn(BaseModel):
    order_part_id: int
    qty: int = Field(ge=1)


class MaterialShipmentCreate(BaseModel):
    order_id: int
    lines: list[MaterialShipmentLineIn] = Field(min_length=1)
    logistics_company: Optional[str] = None
    tracking_no: Optional[str] = None
    shipped_at: Optional[datetime] = None
    remark: Optional[str] = None


class LineReceiptIn(BaseModel):
    line_id: int
    receipt_status: str = Field(default='received', pattern=r'^(received|partial|problem|pending)$')
    received_qty: int = Field(default=0, ge=0)
    problem_note: Optional[str] = None


class MaterialReceiptConfirm(BaseModel):
    lines: list[LineReceiptIn] = Field(min_length=1)


class ProductShipmentLineIn(BaseModel):
    order_part_id: int
    qty: int = Field(ge=1)


class ProductShipmentCreate(BaseModel):
    order_id: int
    lines: list[ProductShipmentLineIn] = Field(min_length=1)
    logistics_company: Optional[str] = None
    tracking_no: Optional[str] = None
    ship_from: Optional[str] = None
    ship_to: Optional[str] = None
    shipped_at: Optional[datetime] = None
    remark: Optional[str] = None


class ProductReceiptConfirm(BaseModel):
    lines: list[LineReceiptIn] = Field(min_length=1)


class ForceStageBody(BaseModel):
    stage: str = Field(..., description='目标阶段')


@order_fulfillment_controller.get('/dashboard', summary='履约总看板')
async def get_dashboard(query_db: Annotated[AsyncSession, DBSessionDependency()]):
    data = await OrderFulfillmentService.get_dashboard(query_db)
    return ResponseUtil.success(data=data)


@order_fulfillment_controller.get('/orders', summary='进行中工单（履约）')
async def list_fulfillment_orders(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    stage: Optional[str] = Query(default=None),
):
    rows = await OrderFulfillmentService.list_open_orders_for_fulfillment(query_db, stage)
    return ResponseUtil.success(data=rows)


@order_fulfillment_controller.get('/order/{order_id}/parts', summary='工单零件行')
async def get_order_parts(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    order_id: int = Path(...),
):
    parts = await OrderFulfillmentService.get_order_parts_detail(query_db, order_id)
    return ResponseUtil.success(data=parts)


@order_fulfillment_controller.post('/material-shipment', summary='录入原料发货（我方）')
async def create_material_shipment(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    body: MaterialShipmentCreate,
):
    try:
        ship = await OrderFulfillmentService.create_material_shipment(
            query_db,
            body.order_id,
            [ln.model_dump() for ln in body.lines],
            body.logistics_company,
            body.tracking_no,
            body.shipped_at,
            body.remark,
            current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(data={'id': ship.id, 'shipment_no': ship.shipment_no}, msg='原料发货已录入')


@order_fulfillment_controller.get('/material-shipment/list', summary='原料发货列表')
async def list_material_shipments(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    order_id: int = Query(...),
):
    rows = await OrderFulfillmentService.list_material_shipments(query_db, order_id)
    return ResponseUtil.success(data=rows)


@order_fulfillment_controller.post(
    '/material-shipment/{shipment_id}/confirm-receipt',
    summary='加工方确认原料收货',
)
async def confirm_material_receipt(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    shipment_id: int = Path(...),
    body: MaterialReceiptConfirm = ...,
):
    try:
        await OrderFulfillmentService.confirm_material_receipt(
            query_db, shipment_id, [ln.model_dump() for ln in body.lines], current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(msg='原料收货已确认')


@order_fulfillment_controller.post('/product-shipment', summary='加工方成品发货')
async def create_product_shipment(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    body: ProductShipmentCreate,
):
    try:
        ship = await OrderFulfillmentService.create_product_shipment(
            query_db,
            body.order_id,
            [ln.model_dump() for ln in body.lines],
            body.logistics_company,
            body.tracking_no,
            body.ship_from,
            body.ship_to,
            body.shipped_at,
            body.remark,
            current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(data={'id': ship.id, 'shipment_no': ship.shipment_no}, msg='成品发货已提交')


@order_fulfillment_controller.get('/product-shipment/list', summary='成品发货列表')
async def list_product_shipments(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    order_id: int = Query(...),
):
    rows = await OrderFulfillmentService.list_product_shipments(query_db, order_id)
    return ResponseUtil.success(data=rows)


@order_fulfillment_controller.post(
    '/product-shipment/{shipment_id}/confirm-receipt',
    summary='我方确认成品到货（兼容旧接口，仅做到货确认）',
)
async def confirm_product_receipt(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    shipment_id: int = Path(...),
    body: ProductReceiptConfirm = ...,
):
    try:
        await OrderFulfillmentService.confirm_product_receipt(
            query_db, shipment_id, [ln.model_dump() for ln in body.lines],
            current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(msg='到货确认已提交')


@order_fulfillment_controller.put('/order/{order_id}/stage', summary='管理员强制改阶段')
async def force_order_stage(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Path(...),
    body: ForceStageBody = ...,
):
    if body.stage not in ORDER_STAGES:
        return ResponseUtil.failure(msg='无效阶段')
    try:
        order = await OrderFulfillmentService.force_stage(
            query_db, order_id, body.stage, current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(data={'id': order.id, 'status': order.status, 'stage': order.stage})


class CancelBody(BaseModel):
    reason: Optional[str] = None


@order_fulfillment_controller.get('/order/{order_id}/cancel-info', summary='撤单前置信息')
async def get_cancel_info(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    order_id: int = Path(...),
):
    info = await OrderFulfillmentService.get_cancel_info(query_db, order_id)
    return ResponseUtil.success(data=info)


@order_fulfillment_controller.post('/order/{order_id}/cancel', summary='撤单')
async def cancel_order(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Path(...),
    body: CancelBody = ...,
):
    try:
        result = await OrderFulfillmentService.cancel_order(
            query_db, order_id, body.reason, current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(data=result, msg='撤单成功')


@order_fulfillment_controller.post('/order/{order_id}/confirm-return', summary='确认退货到货')
async def confirm_return_received(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Path(...),
):
    try:
        result = await OrderFulfillmentService.confirm_return_received(
            query_db, order_id, current_user.user.user_id,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(data=result, msg='退货到货已确认，库存已恢复')
