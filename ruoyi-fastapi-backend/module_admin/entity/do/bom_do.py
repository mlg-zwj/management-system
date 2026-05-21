from datetime import datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Numeric, SmallInteger, String, Text, func, select
from sqlalchemy.orm import column_property

from config.database import Base
from module_admin.entity.do.inbound_allocation_do import InboundAllocation


class Bom(Base):
    """
    物料清单表
    """

    __tablename__ = "bom"

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    bom_no = Column(String(50), nullable=True, default="", comment="BOM编号")
    mold_id = Column(BigInteger, nullable=True, comment="模具ID")
    part_id = Column(BigInteger, nullable=True, comment="零件ID")
    material_id = Column(BigInteger, nullable=True, comment="物料ID")
    material_name = Column(String(200), nullable=True, default="", comment="物料名称")
    specification = Column(String(100), nullable=True, default="", comment="规格型号")
    length = Column(Numeric(14, 3), nullable=True, comment="长")
    width = Column(Numeric(14, 3), nullable=True, comment="宽")
    height = Column(Numeric(14, 3), nullable=True, comment="高")
    quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="需求数量")
    unit = Column(String(20), nullable=True, default="", comment="单位")
    weight = Column(Numeric(14, 3), nullable=True, comment="重量")
    heat_treatment = Column(String(100), nullable=True, comment="热处理")
    material_unit_price = Column(Numeric(14, 2), nullable=True, comment="材料单价")
    material_fee = Column(Numeric(14, 2), nullable=True, comment="材料费")
    heat_treatment_unit_price = Column(Numeric(14, 2), nullable=True, comment="热处理单价")
    heat_treatment_fee = Column(Numeric(14, 2), nullable=True, comment="热处理费")
    process_name = Column(String(200), nullable=True, comment="工艺")
    processing_fee = Column(Numeric(14, 2), nullable=True, comment="加工费")
    total_amount = Column(Numeric(14, 2), nullable=True, comment="总计")
    stock_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="库存数量")
    shortage_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="缺料数量")
    allocated_quantity = column_property(
        select(func.coalesce(func.sum(InboundAllocation.allocated_quantity), 0))
        .where(InboundAllocation.bom_id == id)
        .correlate_except(InboundAllocation)
        .scalar_subquery()
    )
    is_purchased = Column(SmallInteger, nullable=True, default=0, comment="是否已采购")
    purchase_id = Column(BigInteger, nullable=True, comment="采购单ID")
    expected_date = Column(Date, nullable=True, comment="预计到货日期")
    remark = Column(Text, nullable=True, comment="备注")
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment="更新时间")
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment="软删除标记")
    created_by = Column(BigInteger, nullable=True, comment="创建人")
    updated_by = Column(BigInteger, nullable=True, comment="更新人")
