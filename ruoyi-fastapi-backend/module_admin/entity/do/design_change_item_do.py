from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, String, Numeric, Text, SmallInteger

from config.database import Base


class DesignChangeItem(Base):
    """
    设变明细表
    """
    __tablename__ = 'design_change_item'
    __table_args__ = {'comment': '设变明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    change_id = Column(BigInteger, nullable=False, comment='设变申请ID')
    item_no = Column(String(50), nullable=False, comment='明细编号')
    item_type = Column(SmallInteger, nullable=False, comment='变更类型：1-零件变更 2-工艺变更 3-材料变更 4-其他')
    part_id = Column(BigInteger, nullable=True, comment='关联零件ID')
    part_no = Column(String(50), nullable=True, comment='零件编号')
    part_name = Column(String(200), nullable=True, comment='零件名称')
    process_id = Column(BigInteger, nullable=True, comment='关联工艺ID')
    process_name = Column(String(200), nullable=True, comment='工艺名称')
    operation_id = Column(BigInteger, nullable=True, comment='关联工序ID')
    operation_no = Column(String(50), nullable=True, comment='工序编号')
    operation_name = Column(String(200), nullable=True, comment='工序名称')
    before_content = Column(Text, nullable=True, comment='变更前内容')
    after_content = Column(Text, nullable=True, comment='变更后内容')
    change_reason = Column(Text, nullable=True, comment='变更原因')
    estimated_cost = Column(Numeric(14, 2), nullable=True, comment='预估费用')
    estimated_hours = Column(Numeric(10, 2), nullable=True, comment='预估工时')
    actual_cost = Column(Numeric(14, 2), nullable=True, comment='实际费用')
    actual_hours = Column(Numeric(10, 2), nullable=True, comment='实际工时')
    status = Column(SmallInteger, nullable=False, default=1, comment='状态：1-待执行 2-执行中 3-已完成 4-已取消')
    executor_id = Column(BigInteger, nullable=True, comment='执行人ID')
    executor_name = Column(String(50), nullable=True, comment='执行人姓名')
    start_time = Column(DateTime, nullable=True, comment='开始时间')
    finish_time = Column(DateTime, nullable=True, comment='完成时间')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=False, comment='创建人ID')
    updated_by = Column(BigInteger, nullable=True, comment='更新人ID')
