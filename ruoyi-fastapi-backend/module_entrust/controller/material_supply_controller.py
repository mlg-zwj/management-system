"""
供料处理 — 根据委外类型+工序位置判断供料来源，创建原料发货
"""
from typing import Annotated, Optional

from fastapi import Path
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_entrust.service.material_supply_service import MaterialSupplyService
from utils.response_util import ResponseUtil

material_supply_controller = APIRouterPro(
    prefix='/entrust/material-supply',
    order_num=21,
    tags=['委外管理-供料处理'],
    dependencies=[PreAuthDependency()],
)


class SupplyShipmentRequest(BaseModel):
    """创建供料发货请求"""
    lines: list[dict] = Field(..., description='发货明细 [{order_part_id, qty}]')
    source_type: str = Field(..., description='供料来源：material_stock/semi_finished_stock/purchase_direct')
    logistics_company: Optional[str] = Field(default=None, description='物流公司')
    tracking_no: Optional[str] = Field(default=None, description='运单号')
    remark: Optional[str] = Field(default=None, description='备注')


class AutoSplitShipmentRequest(BaseModel):
    """自动拆分发货请求（物料库优先，不足走采购直发）"""
    lines: list[dict] = Field(..., description='发货明细 [{order_part_id, qty}]')
    logistics_company: Optional[str] = Field(default=None, description='物流公司')
    tracking_no: Optional[str] = Field(default=None, description='运单号')
    remark: Optional[str] = Field(default=None, description='备注')


@material_supply_controller.get(
    '/order/{order_id}',
    summary='查询工单供料处理数据',
    response_model=DataResponseModel,
)
async def get_supply_info(
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Path(..., description='工单ID'),
):
    """
    获取工单的供料处理完整信息：
    - 工单基本信息 + 加工商地址
    - 委外类型 + 各零件供料来源判断
    - 发货状态（未发货/部分发货/已发货）
    """
    result = await MaterialSupplyService.get_supply_info(db=db, order_id=order_id)
    return ResponseUtil.success(data=result)


@material_supply_controller.post(
    '/order/{order_id}/ship',
    summary='创建供料发货',
    response_model=DataResponseModel,
)
async def create_supply_shipment(
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Path(..., description='工单ID'),
    req: SupplyShipmentRequest = None,
):
    """
    创建供料发货单。

    source_type 根据委外类型和工序位置自动判断：
    - 零件委外 → material_stock（物料库）或 purchase_direct（采购直发）
    - 工序委外 + 第一道工序 → material_stock 或 purchase_direct
    - 工序委外 + 非第一道工序 → semi_finished_stock（半成品库）
    """
    user_id = current_user.user.user_id if current_user and current_user.user else None
    result = await MaterialSupplyService.create_supply_shipment(
        db=db,
        order_id=order_id,
        lines=req.lines,
        source_type=req.source_type,
        logistics_company=req.logistics_company,
        tracking_no=req.tracking_no,
        remark=req.remark,
        user_id=user_id or 0,
    )
    return ResponseUtil.success(data=result)


@material_supply_controller.post(
    '/order/{order_id}/auto-split-ship',
    summary='自动拆分发货（物料库优先，不足走采购直发）',
    response_model=DataResponseModel,
)
async def create_auto_split_shipment(
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Path(..., description='工单ID'),
    req: AutoSplitShipmentRequest = None,
):
    """
    自动拆分发货：
    - 零件委外 / 工序委外第一道：物料库优先发，不足部分自动走采购直发
    - 工序委外非第一道：全部走半成品库
    - 数量由系统根据库存和采购量自动计算，无需手动选择来源
    """
    user_id = current_user.user.user_id if current_user and current_user.user else None
    result = await MaterialSupplyService.create_auto_split_shipment(
        db=db,
        order_id=order_id,
        lines=req.lines,
        logistics_company=req.logistics_company,
        tracking_no=req.tracking_no,
        remark=req.remark,
        user_id=user_id or 0,
    )
    return ResponseUtil.success(data=result)


@material_supply_controller.get(
    '/order/{order_id}/shipments',
    summary='查询工单的发货记录',
    response_model=DataResponseModel,
)
async def list_supply_shipments(
    db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    order_id: int = Path(..., description='工单ID'),
):
    """查询工单的所有供料发货记录"""
    result = await MaterialSupplyService.list_shipments(db=db, order_id=order_id)
    return ResponseUtil.success(data=result)
