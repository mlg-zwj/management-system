from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String, Text

from config.database import Base


class AuxiliaryResource(Base):
    """
    辅资源表
    """

    __tablename__ = 'auxiliary_resource'
    __table_args__ = {'comment': '辅资源表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    code = Column(String(50), nullable=False, comment='编码')
    type = Column(String(100), nullable=False, comment='类型')
    quantity = Column(Integer, nullable=False, comment='数量')
    installation_duration = Column(String(50), nullable=True, comment='安装时长')
    disassembly_duration = Column(String(50), nullable=True, comment='拆卸时长')
    description = Column(Text, nullable=True, comment='描述')
    created_by = Column(BigInteger, nullable=False, comment='创建人')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    remark = Column(Text, nullable=True, comment='备注')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
