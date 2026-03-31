from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class Unit(Base):
    """
    往来单位表
    """
    __tablename__ = 'md_unit'
    __table_args__ = {'comment': '往来单位表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='id')
    unit_code = Column(String(50), nullable=False, unique=True, comment='单位编码')
    unit_name = Column(String(200), nullable=False, comment='单位名称')
    unit_type = Column(SmallInteger, nullable=False, comment='单位类型：1-客户，2-供应商，3-委外')
    contact_name = Column(String(100), nullable=True, comment='联系人')
    contact_phone = Column(String(30), nullable=True, comment='联系电话')
    payment_terms = Column(String(50), nullable=True, comment='付款条件')
    status = Column(String(20), nullable=False, default='active', comment='状态：active-启用，inactive-停用')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='是否删除')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
