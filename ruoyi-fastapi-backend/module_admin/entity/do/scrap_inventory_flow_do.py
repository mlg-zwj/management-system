from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String, Text

from config.database import Base


class ScrapInventoryFlow(Base):
    """Scrap inventory flow record."""

    __tablename__ = 'scrap_inventory_flow'
    __table_args__ = {'comment': 'scrap inventory flow record'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    scrap_inventory_id = Column(BigInteger, nullable=False, comment='scrap inventory id')
    flow_type = Column(String(50), nullable=False, comment='transfer_in/adjust/reserve/use/release')
    quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='flow quantity')
    before_quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='before available quantity')
    after_quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='after available quantity')
    business_type = Column(String(50), nullable=True, comment='business type')
    business_id = Column(BigInteger, nullable=True, comment='business id')
    remark = Column(Text, nullable=True, comment='remark')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
