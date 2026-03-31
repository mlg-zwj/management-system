from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class Warehouse(Base):
    __tablename__ = 'warehouse'
    __table_args__ = {'comment': '仓库表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    warehouse_no = Column(String(50), nullable=False, unique=True, comment='仓库编号')
    warehouse_name = Column(String(100), nullable=False, comment='仓库名称')
    warehouse_type = Column(SmallInteger, nullable=True, default=1, comment='仓库类型：1-原材料仓，2-标准件仓，3-模具配件仓，4-半成品仓，5-成品仓，6-工具仓，7-辅料仓')
    location = Column(String(200), nullable=True, comment='仓库位置')
    manager_id = Column(BigInteger, nullable=True, comment='负责人ID')
    manager_name = Column(String(50), nullable=True, comment='负责人姓名')
    phone = Column(String(20), nullable=True, comment='联系电话')
    status = Column(SmallInteger, nullable=True, default=1, comment='状态：0-禁用，1-启用')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
