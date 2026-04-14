from datetime import datetime

from sqlalchemy import BigInteger, CHAR, Column, Date, DateTime, SmallInteger, String, Time

from config.database import Base


class UserWorkTime(Base):
    """
    人员工作时间表
    """

    __tablename__ = 'user_work_time'
    __table_args__ = {'comment': '人员工作时间表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    user_id = Column(BigInteger, nullable=False, comment='用户ID')
    work_date = Column(Date, nullable=False, comment='工作日期')
    end_date = Column(Date, nullable=True, comment='结束日期，跨天夜班时使用')
    start_time = Column(Time, nullable=False, comment='开始时间')
    end_time = Column(Time, nullable=False, comment='结束时间')
    shift_type = Column(String(50), nullable=True, comment='班次类型')
    status = Column(CHAR(1), nullable=True, default='0', comment='状态（0正常 1停用）')
    remark = Column(String(500), nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
