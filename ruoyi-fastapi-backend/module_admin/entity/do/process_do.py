from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class Process(Base):
    __tablename__ = 'process'
    __table_args__ = {'comment': '工艺表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    process_no = Column(String(50), nullable=False, unique=True, comment='工艺编号')
    process_name = Column(String(200), nullable=False, comment='工艺名称')
    is_standard = Column(SmallInteger, nullable=True, default=0, comment='是否标准工艺')
    version = Column(String(20), nullable=True, comment='工艺版本')
    total_hours = Column(Numeric(10, 2), nullable=True, comment='总工时')
    description = Column(Text, nullable=True, comment='工艺描述')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
