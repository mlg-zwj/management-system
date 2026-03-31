from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class Equipment(Base):
    """
    主资源表
    """

    __tablename__ = 'equipment'
    __table_args__ = {'comment': '主资源表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    equipment_code = Column(String(50), nullable=False, unique=True, comment='设备编号')
    category = Column(String(100), nullable=True, comment='类别')
    equipment_name = Column(String(200), nullable=False, comment='设备名称')
    production_capacity = Column(String(50), nullable=True, comment='产能')
    brand = Column(String(100), nullable=True, comment='品牌')
    system_software = Column(String(100), nullable=True, comment='系统软件')
    travel_range = Column(String(200), nullable=True, comment='机台行程')
    model = Column(String(100), nullable=True, comment='设备型号')
    department = Column(String(100), nullable=True, comment='使用部门')
    status = Column(SmallInteger, nullable=False, comment='状态：1-正常，2-维修，3-报废')
    commission_year_month = Column(String(20), nullable=True, comment='启用年月')
    machining_accuracy = Column(String(100), nullable=True, comment='加工精度')
    machining_range = Column(String(200), nullable=True, comment='可加工范围')
    created_by = Column(BigInteger, nullable=False, comment='创建人')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    remark = Column(Text, nullable=True, comment='备注')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
