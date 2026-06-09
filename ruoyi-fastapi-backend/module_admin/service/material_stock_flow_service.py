from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_stock_flow_dao import MaterialStockFlowDao
from module_admin.entity.do.material_stock_flow_do import MaterialStockFlow
from module_admin.entity.vo.material_stock_flow_vo import MaterialStockFlowModel, MaterialStockFlowPageQueryModel


class MaterialStockFlowService:
    FLOW_INBOUND = 'inbound'
    FLOW_OUTBOUND = 'outbound'
    BUSINESS_PURCHASE_DIRECT_TO_OUTSOURCE = 'purchase_direct_to_outsource'
    OUTBOUND_OUTSOURCE = 'outsource'

    @staticmethod
    def _to_decimal(value) -> Decimal:
        if value in (None, ''):
            return Decimal('0')
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))

    @classmethod
    def _label_flow_type(cls, value: str | None) -> str:
        return {'inbound': '入库', 'outbound': '出库'}.get(value or '', value or '')

    @classmethod
    def _label_business_type(cls, value: str | None) -> str:
        return {'purchase_direct_to_outsource': '采购直发委外'}.get(value or '', value or '')

    @classmethod
    def _label_outbound_flag(cls, value: str | None) -> str:
        return {'outsource': '委外'}.get(value or '', value or '')

    @classmethod
    def _to_model(cls, row: MaterialStockFlow) -> MaterialStockFlowModel:
        model = MaterialStockFlowModel.model_validate(row, from_attributes=True)
        model.flow_type_label = cls._label_flow_type(model.flow_type)
        model.business_type_label = cls._label_business_type(model.business_type)
        model.outbound_flag_label = cls._label_outbound_flag(model.outbound_flag)
        return model

    @classmethod
    async def get_list_services(
        cls,
        db: AsyncSession,
        query_object: MaterialStockFlowPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[MaterialStockFlowModel]:
        result = await MaterialStockFlowDao.get_list(db, query_object, is_page)
        if isinstance(result, PageModel):
            result.rows = [cls._to_model(row) for row in result.rows]
            return result
        return [cls._to_model(row) for row in result]

    @classmethod
    async def _generate_flow_no(cls, db: AsyncSession, prefix: str) -> str:
        today = datetime.now().strftime('%Y%m%d')
        base = f'{prefix}{today}'
        max_no = (
            await db.execute(
                select(func.max(MaterialStockFlow.flow_no)).where(MaterialStockFlow.flow_no.like(f'{base}%'))
            )
        ).scalar()
        next_seq = 1
        if max_no:
            try:
                next_seq = int(str(max_no)[len(base):]) + 1
            except (TypeError, ValueError):
                next_seq = 1
        return f'{base}{next_seq:04d}'

    @classmethod
    async def ensure_purchase_direct_outsource_flows(
        cls,
        db: AsyncSession,
        *,
        shipment,
        line,
        order,
        part,
        supplier,
        quantity,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> tuple[MaterialStockFlow | None, MaterialStockFlow | None]:
        qty = cls._to_decimal(quantity)
        if qty <= 0:
            return None, None

        inbound = await MaterialStockFlowDao.get_by_source_line_and_type(
            db,
            cls.BUSINESS_PURCHASE_DIRECT_TO_OUTSOURCE,
            int(line.id),
            cls.FLOW_INBOUND,
        )
        outbound = await MaterialStockFlowDao.get_by_source_line_and_type(
            db,
            cls.BUSINESS_PURCHASE_DIRECT_TO_OUTSOURCE,
            int(line.id),
            cls.FLOW_OUTBOUND,
        )

        if inbound is None:
            inbound = await MaterialStockFlowDao.add(
                db,
                MaterialStockFlow(
                    flow_no=await cls._generate_flow_no(db, 'MSI'),
                    flow_type=cls.FLOW_INBOUND,
                    business_type=cls.BUSINESS_PURCHASE_DIRECT_TO_OUTSOURCE,
                    source_type='purchase_direct',
                    source_id=getattr(shipment, 'id', None),
                    source_no=getattr(shipment, 'shipment_no', None),
                    source_line_id=getattr(line, 'id', None),
                    material_no=getattr(part, 'part_no', None),
                    material_name=getattr(part, 'part_name', None),
                    quantity=qty,
                    outsource_id=getattr(supplier, 'id', None),
                    outsource_name=getattr(supplier, 'name', None),
                    order_id=getattr(order, 'id', None),
                    order_no=getattr(order, 'order_no', None),
                    mold_no=getattr(part, 'mold_code', None),
                    part_no=getattr(part, 'part_no', None),
                    part_name=getattr(part, 'part_name', None),
                    operator_id=operator_id,
                    operator_name=operator_name,
                    flow_time=datetime.now(),
                    remark='采购直发委外收货，虚拟入物料库',
                ),
            )

        if outbound is None:
            outbound = await MaterialStockFlowDao.add(
                db,
                MaterialStockFlow(
                    flow_no=await cls._generate_flow_no(db, 'MSO'),
                    flow_type=cls.FLOW_OUTBOUND,
                    business_type=cls.BUSINESS_PURCHASE_DIRECT_TO_OUTSOURCE,
                    outbound_flag=cls.OUTBOUND_OUTSOURCE,
                    source_type='purchase_direct',
                    source_id=getattr(shipment, 'id', None),
                    source_no=getattr(shipment, 'shipment_no', None),
                    source_line_id=getattr(line, 'id', None),
                    related_flow_id=getattr(inbound, 'id', None),
                    material_no=getattr(part, 'part_no', None),
                    material_name=getattr(part, 'part_name', None),
                    quantity=qty,
                    outsource_id=getattr(supplier, 'id', None),
                    outsource_name=getattr(supplier, 'name', None),
                    order_id=getattr(order, 'id', None),
                    order_no=getattr(order, 'order_no', None),
                    mold_no=getattr(part, 'mold_code', None),
                    part_no=getattr(part, 'part_no', None),
                    part_name=getattr(part, 'part_name', None),
                    operator_id=operator_id,
                    operator_name=operator_name,
                    flow_time=datetime.now(),
                    remark='采购直发委外收货，虚拟出物料库给委外',
                ),
            )

        return inbound, outbound
