from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class WorkOrder(Base):
    """
    工单表
    """
    __tablename__ = 'work_order'
    __table_args__ = {'comment': '工单表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    order_no = Column(String(50), nullable=False, unique=True, comment='工单号')
    schedule_id = Column(BigInteger, nullable=True, comment='排产计划ID')
    schedule_no = Column(String(50), nullable=True, comment='排产单号')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_no = Column(String(50), nullable=True, comment='零件编号')
    part_name = Column(String(100), nullable=True, comment='零件名称')
    operation_id = Column(BigInteger, nullable=True, comment='工序ID')
    operation_no = Column(String(50), nullable=True, comment='工序编号')
    operation_name = Column(String(200), nullable=True, comment='工序名称')
    equipment_id = Column(BigInteger, nullable=True, comment='分配设备ID')
    equipment_no = Column(String(50), nullable=True, comment='设备编号')
    equipment_name = Column(String(200), nullable=True, comment='设备名称')
    worker_id = Column(BigInteger, nullable=True, comment='分配人员ID')
    worker_name = Column(String(50), nullable=True, comment='分配人员姓名')
    plan_quantity = Column(Numeric(10, 3), nullable=True, comment='计划数量')
    completed_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='完成数量')
    qualified_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='合格数量')
    unqualified_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment='不合格数量')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-待开工，1-进行中，2-暂停，3-已完成，4-已取消')
    priority = Column(SmallInteger, nullable=True, default=0, comment='优先级')
    plan_start_time = Column(DateTime, nullable=True, comment='计划开始时间')
    plan_end_time = Column(DateTime, nullable=True, comment='计划结束时间')
    actual_start_time = Column(DateTime, nullable=True, comment='实际开始时间')
    actual_end_time = Column(DateTime, nullable=True, comment='实际结束时间')
    plan_hours = Column(Numeric(10, 2), nullable=True, comment='计划工时(小时)')
    actual_hours = Column(Numeric(10, 2), nullable=True, comment='实际工时(小时)')
    progress = Column(SmallInteger, nullable=True, default=0, comment='完成进度(%)')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
