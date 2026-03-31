from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class MaterialCheckRecord(Base):
    """
    物料齐套检查记录表
    """
    __tablename__ = 'material_check_record'
    __table_args__ = {'comment': '物料齐套检查记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    check_no = Column(String(50), nullable=False, unique=True, comment='检查单号')
    mold_id = Column(BigInteger, nullable=False, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    mold_name = Column(String(200), nullable=True, comment='模具名称')
    project_id = Column(BigInteger, nullable=True, comment='项目ID')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    project_name = Column(String(200), nullable=True, comment='项目名称')
    total_items = Column(Integer, nullable=True, default=0, comment='物料总项数')
    complete_items = Column(Integer, nullable=True, default=0, comment='齐套项数')
    incomplete_items = Column(Integer, nullable=True, default=0, comment='缺料项数')
    complete_rate = Column(Numeric(5, 2), nullable=True, default=0, comment='齐套率(%)')
    status = Column(SmallInteger, nullable=True, default=0, comment='状态：0-检查中，1-已完成')
    check_result = Column(SmallInteger, nullable=True, comment='检查结果：0-不齐套，1-齐套')
    checker_id = Column(BigInteger, nullable=True, comment='检查人ID')
    checker_name = Column(String(50), nullable=True, comment='检查人姓名')
    check_time = Column(DateTime, nullable=True, comment='检查时间')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
