from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String, Text

from config.database import Base


class MaterialStockFlow(Base):
    """Material stock reconciliation flow."""

    __tablename__ = 'material_stock_flow'
    __table_args__ = {'comment': 'material stock reconciliation flow'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    flow_no = Column(String(64), nullable=False, unique=True, comment='flow no')
    flow_type = Column(String(20), nullable=False, comment='inbound/outbound')
    business_type = Column(String(50), nullable=False, comment='business type')
    outbound_flag = Column(String(50), nullable=True, comment='outbound flag')
    source_type = Column(String(50), nullable=True, comment='source type')
    source_id = Column(BigInteger, nullable=True, comment='source id')
    source_no = Column(String(100), nullable=True, comment='source no')
    source_line_id = Column(BigInteger, nullable=True, comment='source line id')
    related_flow_id = Column(BigInteger, nullable=True, comment='related flow id')
    material_id = Column(BigInteger, nullable=True, comment='material id')
    material_no = Column(String(50), nullable=True, comment='material no')
    material_name = Column(String(200), nullable=True, comment='material name')
    specification = Column(String(200), nullable=True, comment='specification')
    unit = Column(String(20), nullable=True, comment='unit')
    quantity = Column(Numeric(12, 3), nullable=False, default=0, comment='quantity')
    supplier_id = Column(BigInteger, nullable=True, comment='supplier id')
    supplier_name = Column(String(200), nullable=True, comment='supplier name')
    outsource_id = Column(BigInteger, nullable=True, comment='outsource processor id')
    outsource_name = Column(String(200), nullable=True, comment='outsource processor name')
    order_id = Column(BigInteger, nullable=True, comment='related order id')
    order_no = Column(String(100), nullable=True, comment='related order no')
    mold_no = Column(String(50), nullable=True, comment='mold no')
    part_no = Column(String(64), nullable=True, comment='part no')
    part_name = Column(String(200), nullable=True, comment='part name')
    operator_id = Column(BigInteger, nullable=True, comment='operator id')
    operator_name = Column(String(100), nullable=True, comment='operator name')
    flow_time = Column(DateTime, nullable=False, default=datetime.now, comment='flow time')
    remark = Column(Text, nullable=True, comment='remark')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='created at')
