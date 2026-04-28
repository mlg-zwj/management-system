from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class WorkReport(Base):
    """
    工单报工记录表
    """

    __tablename__ = 'work_report'
    __table_args__ = {'comment': '工单报工记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    order_id = Column(BigInteger, nullable=False, comment='工单ID')
    order_no = Column(String(50), nullable=True, comment='工单号')
    mold_no = Column(String(100), nullable=True, comment='模具号')
    part_no = Column(String(100), nullable=True, comment='零件号')
    part_name = Column(String(200), nullable=True, comment='零件名称')
    worker_id = Column(BigInteger, nullable=True, comment='报工人ID')
    worker_name = Column(String(50), nullable=True, comment='报工人姓名')
    report_type = Column(
        SmallInteger, nullable=True, default=1, comment='执行类型：1-开工，2-报工(历史保留)，3-完工，4-关闭，5-质检'
    )
    report_quantity = Column(Numeric(10, 3), nullable=True, comment='本次数量（完工数量或质检数量）')
    qualified_quantity = Column(Numeric(10, 3), nullable=True, comment='合格数量')
    unqualified_quantity = Column(Numeric(10, 3), nullable=True, comment='不合格数量')
    work_hours = Column(Numeric(10, 2), nullable=True, comment='工时(小时)')
    start_time = Column(DateTime, nullable=True, comment='开始时间')
    end_time = Column(DateTime, nullable=True, comment='结束时间')
    equipment_id = Column(BigInteger, nullable=True, comment='使用设备ID')
    equipment_name = Column(String(200), nullable=True, comment='使用设备名称')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
