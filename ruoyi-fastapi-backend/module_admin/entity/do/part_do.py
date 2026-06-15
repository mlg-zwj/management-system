from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, SmallInteger, String

from config.database import Base


class Part(Base):
    """零件实体。"""

    __tablename__ = 'part'
    __table_args__ = {'comment': '零件表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    part_no = Column(String(50), nullable=False, comment='零件编号')
    part_name = Column(String(200), nullable=False, comment='零件名称')
    mold_id = Column(BigInteger, nullable=True, comment='模具ID')
    mold_no = Column(String(50), nullable=True, comment='模具编号')
    process_id = Column(String(32), nullable=True, comment='工艺路线ID')
    process_name = Column(String(200), nullable=True, comment='工艺路线名称')
    category = Column(String(50), nullable=True, comment='零件类别')
    material = Column(String(100), nullable=True, comment='材料')
    weight = Column(Numeric(10, 2), nullable=True, comment='重量(KG)')
    dimension = Column(String(100), nullable=True, comment='规格尺寸')
    drawing_no = Column(String(50), nullable=True, comment='图纸编号')
    drawing_version = Column(String(20), nullable=True, comment='图纸版本')
    hardness = Column(String(50), nullable=True, comment='硬度要求')
    surface_treatment = Column(String(100), nullable=True, comment='表面处理')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    length = Column(Numeric(10, 2), nullable=True, comment='长度(mm)')
    width = Column(Numeric(10, 2), nullable=True, comment='宽度(mm)')
    height = Column(Numeric(10, 2), nullable=True, comment='高度(mm)')
    quantity = Column(Integer, nullable=True, default=1, comment='数量')
    completed_quantity = Column(Integer, nullable=True, comment='已完成数量')
    status = Column(String(20), nullable=True, comment='状态 pending/machining/outsourcing/completed')
    import_status = Column(String(32), nullable=True, comment='导入状态')
    last_import_task_id = Column(String(64), nullable=True, comment='最近导入任务ID')
    last_import_error = Column(String(500), nullable=True, comment='最近导入错误')
    last_verified_at = Column(DateTime, nullable=True, comment='最近校验时间')
    nc_program_status = Column(String(32), nullable=True, comment='NC校验快照状态')
    nc_program_status_label = Column(String(32), nullable=True, comment='NC校验快照状态标签')
    nc_program_check_message = Column(String(1000), nullable=True, comment='NC校验说明')
    nc_program_missing_names = Column(String(2000), nullable=True, comment='缺失NC程序名称列表')
    nc_program_verified_at = Column(DateTime, nullable=True, comment='NC校验完成时间')
    nc_program_check_source = Column(String(64), nullable=True, comment='NC校验来源')
    nc_program_check_version = Column(String(32), nullable=True, comment='NC校验规则版本')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
