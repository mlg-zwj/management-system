from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String, Text

from config.database import Base


class PartCheckRecord(Base):
    __tablename__ = 'part_check_record'
    __table_args__ = {'comment': '零件齐套检查记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    check_no = Column(String(50), nullable=False, unique=True, comment='检查单号')
    mold_id = Column(BigInteger, nullable=False, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    total_parts = Column(Integer, nullable=True, default=0, comment='零件总数')
    complete_parts = Column(Integer, nullable=True, default=0, comment='已完成零件数')
    incomplete_parts = Column(Integer, nullable=True, default=0, comment='未完成零件数')
    complete_rate = Column(Integer, nullable=True, default=0, comment='完成率(%)')
    check_result = Column(SmallInteger, nullable=True, default=0, comment='检查结果：0-不齐套，1-齐套')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-待检查，1-已完成')
    checker_id = Column(BigInteger, nullable=True, comment='检查人ID')
    checker_name = Column(String(50), nullable=True, comment='检查人姓名')
    check_time = Column(DateTime, nullable=True, comment='检查时间')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')


class PartCheckDetail(Base):
    __tablename__ = 'part_check_detail'
    __table_args__ = {'comment': '零件齐套检查明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    record_id = Column(BigInteger, nullable=False, comment='检查记录ID')
    check_no = Column(String(50), nullable=True, comment='检查单号')
    part_id = Column(BigInteger, nullable=True, comment='零件ID')
    part_no = Column(String(50), nullable=True, comment='零件编号')
    part_name = Column(String(100), nullable=True, comment='零件名称')
    process_id = Column(BigInteger, nullable=True, comment='工艺ID')
    process_name = Column(String(200), nullable=True, comment='工艺名称')
    total_operations = Column(Integer, nullable=True, default=0, comment='工序总数')
    completed_operations = Column(Integer, nullable=True, default=0, comment='已完成工序数')
    progress = Column(Integer, nullable=True, default=0, comment='完成进度(%)')
    is_complete = Column(SmallInteger, nullable=True, default=0, comment='是否完成：0-未完成，1-已完成')
    remark = Column(String(500), nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
