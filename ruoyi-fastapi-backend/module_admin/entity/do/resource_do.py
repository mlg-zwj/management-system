from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Column, Date, DateTime, Integer, Numeric, String, Text

from config.database import Base


class Resource(Base):
    """
    资源表
    """

    __tablename__ = 'resource'
    __table_args__ = {'comment': '资源表'}

    name = Column(String, primary_key=True, nullable=False, comment='资源编码')
    description = Column(String, nullable=True, comment='资源描述')
    category = Column(String, nullable=True, comment='资源分类')
    subcategory = Column(String, nullable=True, comment='资源子分类')
    type = Column(String, nullable=True, comment='资源类型')
    constrained = Column(Boolean, nullable=True, comment='是否受限')
    maximum = Column(Numeric(20, 8), nullable=True, comment='最大值')
    cost = Column(Numeric(20, 8), nullable=True, comment='成本')
    setup = Column(String, nullable=True, comment='准备规则')
    location_id = Column(String, nullable=True, comment='位置')
    available_id = Column(String, nullable=True, comment='可用日历')
    efficiency = Column(Numeric(20, 8), nullable=True, comment='效率')
    efficiency_calendar_id = Column(String, nullable=True, comment='效率日历')
    maximum_calendar_id = Column(String, nullable=True, comment='最大值日历')
    owner_id = Column(String, nullable=True, comment='父资源')
    setupmatrix_id = Column(String, nullable=True, comment='切换矩阵')
    lft = Column(Integer, nullable=True, comment='树左值')
    rght = Column(Integer, nullable=True, comment='树右值')
    lvl = Column(Integer, nullable=True, comment='树层级')
    source = Column(String, nullable=True, comment='来源')
    lastmodified = Column(DateTime(timezone=True), nullable=False, default=datetime.now, comment='最后修改时间')
    machine_precision = Column(String, nullable=True, comment='机床精度')
    machine_status = Column(String, nullable=True, comment='机床状态')
    machine_type = Column(String, nullable=True, comment='机床类型')
    maintenance_date = Column(Date, nullable=True, comment='维保日期')
    rated_capacity_hours = Column(Numeric(15, 6), nullable=True, comment='额定工时')
    workshop = Column(String, nullable=True, comment='车间')
    overloadcount = Column(Integer, nullable=True, comment='超载次数')
    capacity = Column(Integer, nullable=True, comment='容量')
    min_run_time = Column(Integer, nullable=True, comment='最小运行时间')
    max_start_stop = Column(Integer, nullable=True, comment='最大启停次数')
    hourly_rate = Column(Numeric(10, 2), nullable=True, comment='小时费率')
    brand = Column(String(100), nullable=True, comment='品牌')
    machine_stroke = Column(String(100), nullable=True, comment='行程')
    equipment_model = Column(String(100), nullable=True, comment='设备型号')
    commission_date = Column(String(50), nullable=True, comment='启用日期')
    machining_precision = Column(Numeric, nullable=True, comment='加工精度')
    system_software = Column(String(100), nullable=True, comment='系统软件')
    part_size_range = Column(String(255), nullable=True, comment='加工范围')
    remark = Column(Text, nullable=True, comment='备注')
    capacity_text = Column(String(100), nullable=True, comment='产能文本')
