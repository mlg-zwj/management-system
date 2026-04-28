from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String, Text

from config.database import Base


class Mold(Base):
    """
    模具表
    """

    __tablename__ = 'mold'
    __table_args__ = {'comment': '模具表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    mold_no = Column(String(50), nullable=False, unique=True, comment='模具编号')
    mold_name = Column(String(200), nullable=False, comment='模具名称')
    project_id = Column(BigInteger, nullable=True, comment='项目ID')
    project_no = Column(String(50), nullable=True, comment='项目编号')
    mold_type = Column(String(50), nullable=True, comment='模具类型')
    cavity_num = Column(Integer, nullable=True, comment='型腔数')
    material = Column(String(100), nullable=True, comment='模具材料')
    weight = Column(Numeric(10, 2), nullable=True, comment='重量(KG)')
    dimension = Column(String(100), nullable=True, comment='尺寸')
    drawing_no = Column(String(50), nullable=True, comment='图号')
    drawing_version = Column(String(20), nullable=True, comment='图纸版本')
    quantity = Column(Integer, nullable=True, comment='模具数量')
    completed_quantity = Column(Integer, nullable=True, comment='完成数量')
    material_complete = Column(SmallInteger, nullable=True, comment='材料齐套：0否 1是')
    part_complete = Column(SmallInteger, nullable=True, comment='零件齐套：0否 1是')
    material_complete_date = Column(DateTime, nullable=True, comment='材料齐套日期')
    part_complete_date = Column(DateTime, nullable=True, comment='零件齐套日期')
    status = Column(String(20), nullable=True, comment='状态')
    planned_start_time = Column(DateTime, nullable=True, comment='计划开始时间')
    planned_end_time = Column(DateTime, nullable=True, comment='计划结束时间')
    actual_start_time = Column(DateTime, nullable=True, comment='实际开始时间')
    actual_end_time = Column(DateTime, nullable=True, comment='实际完成时间')
    priority = Column(SmallInteger, nullable=True, comment='优先级')
    assembly_status = Column(SmallInteger, nullable=True, comment='装配状态')
    trial_status = Column(SmallInteger, nullable=True, comment='试模状态：0-待试模 1-试模中 2-试模成功 3-试模失败')
    trial_count = Column(SmallInteger, nullable=True, comment='试模次数')
    trial_date = Column(DateTime, nullable=True, comment='最近试模日期')
    trial_result = Column(Text, nullable=True, comment='试模结果/问题描述')
    is_complete = Column(SmallInteger, nullable=True, comment='是否完成：0否 1是')
    is_outsourced = Column(SmallInteger, nullable=True, comment='是否委外：0否 1是')
    outsource_status = Column(String(50), nullable=True, comment='委外状态')
    outsource_supplier_id = Column(BigInteger, nullable=True, comment='委外供应商ID')
    outsource_supplier_name = Column(String(100), nullable=True, comment='委外供应商名称')
    outsource_id = Column(String(32), nullable=True, comment='委外单ID')
    import_status = Column(String(32), nullable=True, comment='导入状态')
    last_import_task_id = Column(String(64), nullable=True, comment='最近导入任务ID')
    last_import_at = Column(DateTime, nullable=True, comment='最近导入时间')
    description = Column(Text, nullable=True, comment='描述')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人ID')
    updated_by = Column(BigInteger, nullable=True, comment='更新人ID')


class MoldAmount(Base):
    """
    模具金额表
    """

    __tablename__ = 'mold_amount'
    __table_args__ = {'comment': '模具金额表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    mold_id = Column(BigInteger, nullable=False, comment='关联模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    project_id = Column(BigInteger, nullable=True, comment='关联项目ID')
    contract_id = Column(BigInteger, nullable=True, comment='关联合同ID')
    unit_price = Column(Numeric(14, 2), nullable=False, comment='模具单价')
    quantity = Column(Integer, nullable=False, default=1, comment='模具数量(套)')
    total_amount = Column(Numeric(14, 2), nullable=False, comment='模具总价')
    tax_rate = Column(Numeric(5, 2), nullable=True, default=Decimal('13.00'), comment='税率(%)')
    tax_amount = Column(Numeric(14, 2), nullable=True, comment='税额')
    pretax_amount = Column(Numeric(14, 2), nullable=True, comment='未税金额')
    amount_type = Column(String(20), nullable=True, default='new_mold', comment='金额类型')
    remark = Column(Text, nullable=True, comment='备注')
    created_by = Column(BigInteger, nullable=True, comment='创建人ID')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人ID')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')
